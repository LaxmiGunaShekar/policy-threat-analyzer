"""Pydantic data models for context-aware policy risk analysis results."""

from pydantic import BaseModel, Field


class RiskMatch(BaseModel):
    """A single matched risky clause in the policy text."""
    rule_id: str = Field(description="Unique rule identifier")
    category: str = Field(description="Risk category name")
    severity: str = Field(description="Adjusted severity level: red, yellow, or green")
    base_severity: str = Field(default="", description="Original rule severity before context adjustment")
    severity_label: str = Field(description="Human-readable severity label")
    matched_text: str = Field(description="The exact text that matched the rule")
    context_snippet: str = Field(description="Surrounding text for context (~250 chars on each side)")
    description: str = Field(description="Plain-English explanation of the risk")
    recommendation: str = Field(description="What the user should do")
    context_note: str = Field(default="", description="Why severity was adjusted or reinforced for this app type")
    severity_adjusted: bool = Field(default=False, description="True if app context changed the severity")


class SeverityCounts(BaseModel):
    """Count of matches by severity level."""
    red: int = 0
    yellow: int = 0
    green: int = 0


class ComplianceCheck(BaseModel):
    """A single positive privacy/regulatory protection check."""
    check_id: str
    title: str
    regulation: str
    present: bool
    description: str
    evidence: str = ""


class RiskReport(BaseModel):
    """Complete risk analysis report for a policy document."""
    total_matches: int = Field(description="Total number of flagged clauses")
    overall_risk_score: int = Field(
        ge=0, le=100,
        description="Context-aware weighted risk score from 0 (safe) to 100 (dangerous)"
    )
    risk_level: str = Field(description="Overall risk level: safe, caution, or dangerous")
    severity_counts: SeverityCounts = Field(description="Breakdown of matches by severity")
    app_context: str = Field(default="general", description="Detected or overridden app context key")
    context_label: str = Field(default="General Web / App", description="Human-readable app context label")
    context_description: str = Field(default="", description="Short description of the app context")
    negated_clauses_skipped: int = Field(default=0, description="False-positive negated/user-right clauses filtered out")
    word_count: int = Field(default=0, description="Word count of analyzed text")
    policy_warning: str = Field(default="", description="Warning if text looks too short to be a full policy")
    compliance_checks: list[ComplianceCheck] = Field(
        default_factory=list,
        description="Positive privacy/regulatory safeguards present or missing"
    )
    matches: list[RiskMatch] = Field(
        default_factory=list,
        description="List of all matched clauses with details and context notes"
    )
    summary: str = Field(
        default="",
        description="Rule-based plain-English summary of key findings"
    )


class AnalyzeRequest(BaseModel):
    """Payload for the /analyze endpoint."""
    text: str = Field(..., description="The privacy policy or terms of service text to analyze.")
    url: str | None = Field(default=None, description="Optional URL where the text was found.")
    context_override: str | None = Field(
        default=None,
        description="Optional app context key (e.g. lending_finance, communication_media) to override auto-detection."
    )


class AISummaryRequest(BaseModel):
    """Payload for the hybrid /ai-summary endpoint."""
    text: str = Field(..., description="Policy text to summarize.")
    url: str | None = Field(default=None, description="Optional source URL.")
    context_override: str | None = Field(default=None, description="Optional app context override.")


class AISummaryResponse(BaseModel):
    """Structured AI analysis result."""
    summary: str = Field(description="Plain-English TL;DR summary.")
    source: str = Field(default="gemini", description="'gemini' or 'unavailable'")
    verdict: str = Field(default="unknown", description="'safe', 'caution', 'dangerous', or 'unknown'")
    top_red_flags: list[str] = Field(default_factory=list)
    missing_protections: list[str] = Field(default_factory=list)
    good_signs: list[str] = Field(default_factory=list)
    model: str = Field(default="")
    error: str | None = Field(default=None)


class AskRequest(BaseModel):
    """Payload for the /ask Q&A endpoint."""
    text: str = Field(..., description="Policy text to ground the answer in.")
    question: str = Field(..., description="User's question about the policy.")
    url: str | None = Field(default=None)
    context_override: str | None = Field(default=None)


class AskResponse(BaseModel):
    """Answer to a policy-specific question."""
    answer: str
    source: str = "gemini"
    error: str | None = None
