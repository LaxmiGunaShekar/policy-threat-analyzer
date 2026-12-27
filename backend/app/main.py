from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.engine.ai_service import DEFAULT_MODEL, answer_policy_question, generate_hybrid_ai_summary
from app.engine.context_profiler import list_context_options
from app.engine.risk_engine import RiskAnalyzer
from app.models.schemas import (
    AISummaryRequest,
    AISummaryResponse,
    AnalyzeRequest,
    AskRequest,
    AskResponse,
    RiskReport,
)

APP_VERSION = "3.0.0"

app = FastAPI(
    title="Policy Safeguard — Context-Aware Terms & Privacy Threat Analyzer",
    description="Context-aware rule engine + hybrid Gemini AI API for detecting predatory clauses.",
    version=APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

analyzer = RiskAnalyzer()


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "Policy Safeguard Threat Analyzer Engine is running.",
        "version": APP_VERSION,
        "ai_model": DEFAULT_MODEL,
    }


@app.get("/contexts")
def get_contexts():
    """List available app context profiles for context-aware scoring."""
    return {"contexts": list_context_options()}


@app.post("/analyze", response_model=RiskReport)
def analyze_policy(request: AnalyzeRequest):
    """Fast deterministic, negation-filtered, context-aware rule-based scan."""
    try:
        return analyzer.analyze(
            request.text,
            url=request.url,
            context_override=request.context_override,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")


@app.post("/ai-summary", response_model=AISummaryResponse)
def get_ai_summary(request: AISummaryRequest):
    """Hybrid neuro-symbolic AI summary combining rule-engine findings with Gemini."""
    try:
        report = analyzer.analyze(
            request.text,
            url=request.url,
            context_override=request.context_override,
        )
        return generate_hybrid_ai_summary(
            text=request.text,
            app_context_label=report.context_label,
            risk_score=report.overall_risk_score,
            matches=report.matches,
            compliance=report.compliance_checks,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI summary failed: {exc}")


@app.post("/ask", response_model=AskResponse)
def ask_policy(request: AskRequest):
    """Answer a user's question grounded strictly in the current policy text."""
    try:
        report = analyzer.analyze(
            request.text,
            url=request.url,
            context_override=request.context_override,
        )
        answer, source, err = answer_policy_question(
            text=request.text,
            question=request.question,
            app_context_label=report.context_label,
        )
        return AskResponse(answer=answer, source=source, error=err)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Policy Q&A failed: {exc}")
