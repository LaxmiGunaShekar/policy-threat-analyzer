"""Positive privacy & regulatory compliance checklist (GDPR / CCPA / India DPDPA)."""

import re
from dataclasses import dataclass

from app.models.schemas import ComplianceCheck


@dataclass(frozen=True)
class ComplianceRule:
    check_id: str
    title: str
    regulation: str
    pattern: re.Pattern
    description: str


def _c(pattern: str) -> re.Pattern:
    return re.compile(pattern, re.IGNORECASE | re.DOTALL)


COMPLIANCE_RULES: list[ComplianceRule] = [
    ComplianceRule(
        check_id="NO_SELL",
        title="No Data Selling Pledge",
        regulation="CCPA / DPDPA",
        pattern=_c(r"(?:do\s+not|never|will\s+not)\s+(?:sell|rent|trade)\s+(?:your\s+)?(?:personal\s+)?(?:data|information)"),
        description="Explicitly commits not to sell, rent, or trade your personal data.",
    ),
    ComplianceRule(
        check_id="DELETION_RIGHT",
        title="Data Deletion / Erasure Right",
        regulation="GDPR / DPDPA",
        pattern=_c(r"(?:request|permanent|right\s+to)\s+.{0,35}?(?:delet\w*|eras\w*|remov\w*).{0,35}?(?:account|personal\s+data|data|records)"),
        description="Explains how you can delete your account or request permanent erasure.",
    ),
    ComplianceRule(
        check_id="ENCRYPTION",
        title="Encryption Safeguards",
        regulation="GDPR / ISO 27001",
        pattern=_c(r"(?:encrypt\w*|tls\s*1\.[23]|ssl|aes-?256|in\s+transit\s+and\s+at\s+rest)"),
        description="States that data is protected with industry-standard encryption.",
    ),
    ComplianceRule(
        check_id="DPO_CONTACT",
        title="Privacy / DPO Contact",
        regulation="GDPR / DPDPA",
        pattern=_c(r"(?:data\s+protection\s+officer|grievance\s+officer|\bdpo\b|privacy@|dpo@|legal@)"),
        description="Provides a dedicated contact for privacy inquiries or grievances.",
    ),
    ComplianceRule(
        check_id="ADVANCE_NOTICE",
        title="Advance Notice for Policy Changes",
        regulation="Best Practice",
        pattern=_c(r"(?:at\s+least\s+\d+\s+days?|advance\s+notice|prior\s+notice|notify\s+you\s+(?:before|prior))\s+.{0,40}?(?:chang\w*|updat\w*|effect|material)"),
        description="Commits to notifying you before material policy changes take effect.",
    ),
    ComplianceRule(
        check_id="CHILDREN_SAFEGUARD",
        title="Children's Privacy Safeguard",
        regulation="COPPA / DPDPA",
        pattern=_c(r"(?:do\s+not|does\s+not|never)\s+(?:knowingly\s+)?(?:collect|gather)\s+.{0,30}?(?:child|minor|under\s+(?:13|16|18))"),
        description="Confirms safeguards against collecting data from minors.",
    ),
    ComplianceRule(
        check_id="OPT_OUT",
        title="Cookie / Marketing Opt-Out",
        regulation="GDPR / CCPA",
        pattern=_c(r"(?:opt[\s-]?out|disable\s+cookies|unsubscribe|withdraw\s+(?:your\s+)?consent)"),
        description="Gives users control to opt out of cookies, tracking, or marketing.",
    ),
    ComplianceRule(
        check_id="REGULATION_REF",
        title="Regulatory Framework Mentioned",
        regulation="GDPR / CCPA / DPDPA",
        pattern=_c(r"\b(?:gdpr|ccpa|cpra|dpdp[a]?|coppa|hipaa|digital\s+personal\s+data\s+protection)\b"),
        description="References recognized data protection legislation.",
    ),
]


def run_compliance_checks(text: str) -> list[ComplianceCheck]:
    """Evaluate a normalized policy document against protective compliance signals."""
    results: list[ComplianceCheck] = []
    for rule in COMPLIANCE_RULES:
        match = rule.pattern.search(text or "")
        results.append(
            ComplianceCheck(
                check_id=rule.check_id,
                title=rule.title,
                regulation=rule.regulation,
                present=match is not None,
                description=rule.description,
                evidence=match.group(0).strip()[:160] if match else "",
            )
        )
    return results
