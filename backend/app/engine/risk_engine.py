"""Core context-aware risk analysis engine.

Scans policy text against defined risk rules, filters sentence-level negations
and user-rights statements to cut false positives, applies app-category
proportionality adjustments, checks positive compliance safeguards, and
produces a structured RiskReport.
"""

import re

from app.engine.compliance import run_compliance_checks
from app.engine.context_profiler import (
    ContextProfile,
    detect_context,
    evaluate_clause_context,
)
from app.engine.risk_rules import RISK_RULES, RiskRule
from app.models.schemas import RiskMatch, RiskReport, SeverityCounts

# Negation / protective phrasing that indicates a rule matched a *promise NOT to* do something
_NEGATION_PREFIX_RE = re.compile(
    r"\b(?:do\s+not|does\s+not|did\s+not|don't|doesn't|will\s+not|won't|never|cannot|can\s+not|"
    r"strictly\s+prohibit\w*|no\s+longer|refuse\s+to|refrain\s+from|without\s+selling|"
    r"not\s+knowingly|not\s+sell|not\s+share|not\s+collect|not\s+track|not\s+use|"
    r"neither\s+sell|nor\s+sell|we\s+avoid)\b",
    re.IGNORECASE,
)

# User-empowerment clauses (e.g., "you may request deletion of your account at any time")
_USER_RIGHT_RE = re.compile(
    r"\b(?:you\s+(?:may|can|have\s+the\s+right\s+to)\s+(?:request|delete|remove|erase|export|cancel|close|opt[\s-]?out)|"
    r"request\s+(?:data\s+export\s+or\s+)?(?:permanent\s+)?deletion\s+of\s+your\s+account|"
    r"only\s+if\s+you\s+(?:choose|explicitly\s+opt\s+in)|"
    r"at\s+your\s+request)\b",
    re.IGNORECASE,
)

# Only filter negations for risk categories where "we do NOT X" makes the clause safe
_NEGATION_SENSITIVE_CATEGORIES = {
    "Data Selling to Third Parties",
    "Contact List Access",
    "Location Tracking",
    "Camera & Microphone Access",
    "Children's Data Collection",
    "Biometric Data Collection",
    "Cross-Device Tracking",
    "Indefinite Data Retention",
}

_SEVERITY_LABELS = {"red": "Critical", "yellow": "Warning", "green": "Info"}


class RiskAnalyzer:
    """Analyzes terms/privacy policy text with negation filtering and context awareness."""

    CONTEXT_WINDOW = 250  # characters of surrounding context on each side
    MIN_POLICY_WORDS = 60

    def __init__(self, rules: list[RiskRule] | None = None):
        self.rules = rules if rules is not None else RISK_RULES

    def analyze(
        self,
        text: str,
        url: str | None = None,
        context_override: str | None = None,
    ) -> RiskReport:
        """Run rule-based, negation-filtered, context-aware analysis."""
        if not text or not text.strip():
            profile = detect_context("", url=url, override=context_override)
            return RiskReport(
                total_matches=0,
                overall_risk_score=0,
                risk_level="safe",
                severity_counts=SeverityCounts(),
                app_context=profile.key,
                context_label=profile.display_name,
                context_description=profile.description,
                word_count=0,
                policy_warning="No text provided for analysis.",
                compliance_checks=[],
                matches=[],
                summary="No text provided for analysis.",
            )

        processed_text = self._preprocess(text)
        word_count = len(processed_text.split())
        profile = detect_context(processed_text, url=url, override=context_override)
        matches, skipped_negations = self._find_matches(processed_text, profile)
        severity_counts = self._count_severities(matches)
        score = self._calculate_score(matches, profile)
        risk_level = self._score_to_level(score)
        compliance_checks = run_compliance_checks(processed_text)
        summary = self._generate_rule_summary(matches, score, risk_level, profile, skipped_negations)

        policy_warning = ""
        if word_count < self.MIN_POLICY_WORDS:
            policy_warning = (
                f"Only {word_count} words were scanned. This page may not contain the full "
                "Privacy Policy or Terms of Service — try opening the full policy link or pasting the text."
            )

        return RiskReport(
            total_matches=len(matches),
            overall_risk_score=score,
            risk_level=risk_level,
            severity_counts=severity_counts,
            app_context=profile.key,
            context_label=profile.display_name,
            context_description=profile.description,
            negated_clauses_skipped=skipped_negations,
            word_count=word_count,
            policy_warning=policy_warning,
            compliance_checks=compliance_checks,
            matches=matches,
            summary=summary,
        )

    def _preprocess(self, text: str) -> str:
        """Normalize whitespace and strip edges."""
        return re.sub(r"\s+", " ", text).strip()

    def _sentence_prefix(self, text: str, match_start: int) -> str:
        """Extract text from the start of the current sentence up to the match."""
        # Look back up to 140 characters and stop at the last sentence boundary
        window_start = max(0, match_start - 140)
        prefix = text[window_start:match_start]
        boundary = max(prefix.rfind(". "), prefix.rfind("! "), prefix.rfind("? "), prefix.rfind("; "))
        if boundary != -1:
            prefix = prefix[boundary + 2:]
        return prefix

    def _sentence_window(self, text: str, match_start: int, match_end: int) -> str:
        """Extract the full sentence around a match."""
        w_start = max(0, match_start - 140)
        w_end = min(len(text), match_end + 140)
        left = text[w_start:match_start]
        right = text[match_end:w_end]
        lb = max(left.rfind(". "), left.rfind("! "), left.rfind("? "))
        if lb != -1:
            left = left[lb + 2:]
        rb_candidates = [pos for pos in (right.find(". "), right.find("! "), right.find("? ")) if pos != -1]
        if rb_candidates:
            right = right[:min(rb_candidates)]
        return (left + text[match_start:match_end] + right).strip()

    def _is_false_positive_negation(
        self,
        rule: RiskRule,
        text: str,
        match_start: int,
        match_end: int,
    ) -> bool:
        """Return True if the match is inside a negation or user-rights statement."""
        cat_name = rule.category.display_name
        prefix = self._sentence_prefix(text, match_start)
        matched_lower = text[match_start:match_end].lower()

        # Never suppress the positive COPPA rule (CHILD_002)
        if rule.severity.color == "green":
            return False

        # Filter user-controlled account deletion falsely hitting termination rules
        if cat_name == "Arbitrary Account Termination":
            sentence = self._sentence_window(text, match_start, match_end)
            if _USER_RIGHT_RE.search(sentence):
                return True

        # Filter "without explicit consent" / "no refund" rules — "without"/"no" here IS the risk!
        if rule.rule_id in {"DATA_SELL_005", "TERM_002", "RETAIN_003"}:
            return False

        # Filter negated claims like "We do not sell your personal data with third parties"
        if cat_name in _NEGATION_SENSITIVE_CATEGORIES:
            # If the matched span itself pivots via a contrast word ("however", "but", "except"),
            # the second half may still impose real risk — do not suppress it.
            if re.search(r"\b(?:but|however|except\s+(?:that|when|for)|although)\b", matched_lower):
                return False
            # Check prefix right before match, or beginning of match itself
            if _NEGATION_PREFIX_RE.search(prefix[-65:]):
                # Make sure there is no contrast word ("but", "however", "except") resetting negation
                after_neg = _NEGATION_PREFIX_RE.split(prefix[-65:])[-1]
                if not re.search(r"\b(?:but|however|except|unless|although)\b", after_neg, re.IGNORECASE):
                    return True
            if matched_lower.startswith(("not ", "never ")):
                return True

        return False

    def _find_matches(
        self, processed_text: str, profile: ContextProfile
    ) -> tuple[list[RiskMatch], int]:
        """Run all rules against processed text, filter negations, and apply context weighting."""
        matches: list[RiskMatch] = []
        seen_spans: set[tuple[str, int, int]] = set()
        skipped_negations = 0

        for rule in self.rules:
            for match in rule.pattern.finditer(processed_text):
                span_key = (rule.rule_id, match.start(), match.end())
                if span_key in seen_spans:
                    continue
                seen_spans.add(span_key)

                if self._is_false_positive_negation(rule, processed_text, match.start(), match.end()):
                    skipped_negations += 1
                    continue

                matched_text = match.group(0).strip()
                context = self._extract_context(processed_text, match.start(), match.end())

                base_sev = rule.severity.color
                adj_sev, context_note, was_adjusted = evaluate_clause_context(
                    rule.category.display_name,
                    base_sev,
                    matched_text,
                    profile,
                    rule_id=rule.rule_id,
                )

                matches.append(
                    RiskMatch(
                        rule_id=rule.rule_id,
                        category=rule.category.display_name,
                        severity=adj_sev,
                        base_severity=base_sev,
                        severity_label=_SEVERITY_LABELS.get(adj_sev, rule.severity.label),
                        matched_text=matched_text,
                        context_snippet=context,
                        description=rule.description,
                        recommendation=rule.recommendation,
                        context_note=context_note,
                        severity_adjusted=was_adjusted,
                    )
                )

        severity_order = {"red": 0, "yellow": 1, "green": 2}
        matches.sort(key=lambda m: severity_order.get(m.severity, 99))
        return matches, skipped_negations

    def _extract_context(self, text: str, match_start: int, match_end: int) -> str:
        ctx_start = max(0, match_start - self.CONTEXT_WINDOW)
        ctx_end = min(len(text), match_end + self.CONTEXT_WINDOW)

        if ctx_start > 0:
            space_pos = text.find(" ", ctx_start)
            if space_pos != -1 and space_pos < match_start:
                ctx_start = space_pos + 1

        if ctx_end < len(text):
            space_pos = text.rfind(" ", match_end, ctx_end)
            if space_pos != -1:
                ctx_end = space_pos

        snippet = text[ctx_start:ctx_end].strip()
        if ctx_start > 0:
            snippet = "..." + snippet
        if ctx_end < len(text):
            snippet = snippet + "..."
        return snippet

    def _count_severities(self, matches: list[RiskMatch]) -> SeverityCounts:
        counts = SeverityCounts()
        for m in matches:
            if m.severity == "red":
                counts.red += 1
            elif m.severity == "yellow":
                counts.yellow += 1
            elif m.severity == "green":
                counts.green += 1
        return counts

    def _calculate_score(self, matches: list[RiskMatch], profile: ContextProfile) -> int:
        """Calculate weighted risk score (0-100) by unique category + context bonus."""
        category_weights: dict[str, int] = {}
        for m in matches:
            current = category_weights.get(m.category, 0)
            if m.severity == "red":
                weight = 20
                if m.category in profile.elevated_categories:
                    weight += profile.elevated_bonus
                category_weights[m.category] = max(current, weight)
            elif m.severity == "yellow":
                category_weights[m.category] = max(current, 10)
            elif m.severity == "green":
                category_weights[m.category] = max(current, 2)

        return min(100, sum(category_weights.values()))

    def _score_to_level(self, score: int) -> str:
        if score <= 25:
            return "safe"
        if score <= 55:
            return "caution"
        return "dangerous"

    def _generate_rule_summary(
        self,
        matches: list[RiskMatch],
        score: int,
        level: str,
        profile: ContextProfile,
        skipped_negations: int,
    ) -> str:
        red_categories = sorted({m.category for m in matches if m.severity == "red"})
        yellow_categories = sorted({m.category for m in matches if m.severity == "yellow"})
        total_risk_cats = len(red_categories) + len(yellow_categories)

        parts: list[str] = [f"Context: {profile.display_name}. Risk Score: {score}/100 ({level.upper()})."]
        if not red_categories and not yellow_categories:
            parts.append("No major red flags detected in the scanned policy.")
        else:
            parts.append(f"Flagged issues across {total_risk_cats} risk area(s).")

        if red_categories:
            parts.append(f"Critical concerns: {', '.join(red_categories)}.")

        if skipped_negations > 0:
            parts.append(f"Filtered {skipped_negations} protective/negated clause(s) to reduce false positives.")

        if len(red_categories) >= 3:
            parts.append("Multiple critical red flags detected — exercise extreme caution before agreeing.")
        elif red_categories:
            parts.append("Review the red-flagged clauses below before agreeing.")

        return " ".join(parts)
