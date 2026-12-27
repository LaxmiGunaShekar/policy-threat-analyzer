"""Structured Gemini AI integration for hybrid policy summaries and Q&A.

Always resolves backend/.env relative to this file (regardless of uvicorn cwd)
and automatically falls back across available Gemini flash models if the
primary model hits free-tier quotas (429), deprecation (404), or overload (503).
"""

import json
import os
import re
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from app.models.schemas import AISummaryResponse, ComplianceCheck, RiskMatch

# Always resolve backend/.env relative to this module so it works from any cwd
_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=_ENV_PATH)

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.7-flash",
)


def _model_chain(primary: str | None = None) -> list[str]:
    """Return deduplicated ordered model list starting with primary."""
    seen: set[str] = set()
    chain: list[str] = []
    for m in [primary or DEFAULT_MODEL, *FALLBACK_MODELS]:
        name = (m or "").strip()
        if name and name not in seen:
            seen.add(name)
            chain.append(name)
    return chain


def _extract_json_block(raw: str) -> dict[str, Any] | None:
    """Safely extract a JSON object from model output (with or without code fences)."""
    if not raw:
        return None
    cleaned = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(0)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


def _friendly_error(raw_err: str) -> str:
    """Turn verbose SDK/API errors into concise user-friendly explanations."""
    low = (raw_err or "").lower()
    if "api_key" in low or "invalid key" in low or "permission_denied" in low or "401" in low:
        return "GEMINI_API_KEY appears invalid or missing permissions in backend/.env."
    if "429" in low or "resource_exhausted" in low or "quota" in low:
        return "All configured Gemini free-tier models reached their rate/daily quota. Please try again later."
    if "503" in low or "unavailable" in low:
        return "Gemini servers are temporarily overloaded. Please retry in a few seconds."
    if "404" in low or "not_found" in low:
        return "Configured Gemini model was not found. Update GEMINI_MODEL in backend/.env."
    return raw_err[:220]


def _call_gemini(prompt: str, model_name: str | None = None) -> tuple[str | None, str | None]:
    """Invoke Gemini across the fallback model chain.

    Returns (text, error_message). Never fabricates a 'safe' fallback response.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        return None, "GEMINI_API_KEY is not configured in backend/.env."

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
    except Exception as exc:
        return None, f"Failed to initialize Gemini client: {exc}"

    last_error: str | None = None
    for model in _model_chain(model_name):
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                )
                if response and response.text:
                    return response.text.strip(), None
                last_error = f"{model} returned an empty response."
                break
            except Exception as exc:
                err_str = str(exc)
                last_error = err_str
                # Instant failover on quota exhaustion or missing/deprecated model
                if any(tok in err_str for tok in ("429", "RESOURCE_EXHAUSTED", "404", "NOT_FOUND")):
                    break
                # Short retry once on transient overload before failing over
                if ("503" in err_str or "UNAVAILABLE" in err_str) and attempt == 0:
                    time.sleep(1.5)
                    continue
                break

    return None, _friendly_error(last_error or "Unknown Gemini API error.")


def generate_hybrid_ai_summary(
    text: str,
    app_context_label: str = "General Web / App",
    risk_score: int | None = None,
    matches: list[RiskMatch] | None = None,
    compliance: list[ComplianceCheck] | None = None,
) -> AISummaryResponse:
    """Generate a structured plain-English TL;DR grounded in both policy text and rule findings."""
    policy_excerpt = (text or "")[:30000]
    if not policy_excerpt.strip():
        return AISummaryResponse(
            summary="No policy text was provided for AI analysis.",
            source="unavailable",
            verdict="unknown",
            error="Empty policy text.",
        )

    flagged_lines: list[str] = []
    for m in (matches or [])[:15]:
        flagged_lines.append(f"- [{m.severity.upper()}] {m.category}: \"{m.matched_text}\"")
    flagged_block = "\n".join(flagged_lines) if flagged_lines else "None flagged by rules."

    missing_lines = [c.title for c in (compliance or []) if not c.present]
    missing_block = ", ".join(missing_lines) if missing_lines else "None missing from checklist."

    score_line = f"{risk_score}/100" if risk_score is not None else "Not computed"

    prompt = f"""You are an expert privacy lawyer and consumer advocate reviewing a Privacy Policy / Terms of Service.

APP / SITE CONTEXT: {app_context_label}
RULE-ENGINE RISK SCORE: {score_line}
RULE-ENGINE FLAGGED CLAUSES:
{flagged_block}
MISSING STANDARD PROTECTIONS: {missing_block}

Read the policy text carefully AND cross-check the rule-engine findings above (ignore any false positive if the clause actually protects the user or is negated).

Respond with ONLY a valid JSON object (no markdown commentary outside JSON) using this exact schema:
{{
  "verdict": "safe" | "caution" | "dangerous",
  "tldr": "3-4 crisp plain-English sentences explaining what the user is actually agreeing to and whether it fits a {app_context_label} service.",
  "top_red_flags": ["Up to 4 short bullet strings describing real predatory or unusual risks, or empty array if safe."],
  "missing_protections": ["Up to 3 short bullet strings for important missing rights/protections."],
  "good_signs": ["Up to 3 short bullet strings for user-friendly protections actually present."]
}}

POLICY TEXT:
{policy_excerpt}"""

    raw_text, err = _call_gemini(prompt)
    if err or not raw_text:
        return AISummaryResponse(
            summary="AI analysis is temporarily unavailable. Rely on the rule-based findings in the other tabs.",
            source="unavailable",
            verdict="unknown",
            model=DEFAULT_MODEL,
            error=err,
        )

    parsed = _extract_json_block(raw_text)
    if parsed:
        verdict = str(parsed.get("verdict", "caution")).lower()
        if verdict not in {"safe", "caution", "dangerous"}:
            verdict = "caution"
        tldr = str(parsed.get("tldr", "")).strip() or raw_text
        top_red = [str(x).strip() for x in (parsed.get("top_red_flags") or []) if str(x).strip()][:5]
        missing = [str(x).strip() for x in (parsed.get("missing_protections") or []) if str(x).strip()][:5]
        good = [str(x).strip() for x in (parsed.get("good_signs") or []) if str(x).strip()][:5]

        return AISummaryResponse(
            summary=tldr,
            source="gemini",
            verdict=verdict,
            top_red_flags=top_red,
            missing_protections=missing,
            good_signs=good,
            model=DEFAULT_MODEL,
        )

    return AISummaryResponse(
        summary=raw_text,
        source="gemini",
        verdict="unknown",
        model=DEFAULT_MODEL,
    )


def answer_policy_question(
    text: str,
    question: str,
    app_context_label: str = "General Web / App",
) -> tuple[str, str, str | None]:
    """Answer a user's specific question strictly from the provided policy text.

    Returns (answer, source, error).
    """
    clean_q = (question or "").strip()
    if not clean_q:
        return "Please enter a question about this policy.", "unavailable", "Empty question."
    excerpt = (text or "")[:30000]
    if not excerpt.strip():
        return "No policy text was provided.", "unavailable", "Empty policy text."

    prompt = f"""You are a helpful privacy lawyer assistant answering a user's question strictly using the policy text below.
App/Site Context: {app_context_label}

Rules:
- Answer in 2-4 plain, direct sentences with NO markdown formatting.
- Quote or paraphrase the relevant clause if present.
- If the policy does NOT mention the answer, explicitly say "The policy does not clearly specify this." Do not invent terms.

USER QUESTION: {clean_q}

POLICY TEXT:
{excerpt}"""

    raw_text, err = _call_gemini(prompt)
    if err or not raw_text:
        return (
            err or "AI Q&A is currently unavailable. Please try again in a moment.",
            "unavailable",
            err,
        )
    return raw_text, "gemini", None
