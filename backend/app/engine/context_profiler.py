"""Context profiler for Context-Aware policy risk analysis.

Infers the app/website category from URL, title, and policy text (or honors
an explicit user override) and provides proportionality rules so permissions
are scored relative to what the product legitimately needs.
"""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ContextProfile:
    """Metadata and severity adjustments for a specific app category."""
    key: str
    display_name: str
    description: str
    keywords: tuple[str, ...]
    url_hints: tuple[str, ...]
    # Categories that are EXPECTED / proportional for this app type -> downgrade RED/YELLOW to GREEN
    expected_categories: frozenset[str] = frozenset()
    # Categories that are HIGHLY SUSPICIOUS / disproportionate -> upgrade YELLOW to RED, add extra weight
    elevated_categories: frozenset[str] = frozenset()
    # Extra risk points per unique elevated category match (0 means default)
    elevated_bonus: int = 5


CONTEXT_PROFILES: dict[str, ContextProfile] = {
    "lending_finance": ContextProfile(
        key="lending_finance",
        display_name="Lending & Finance",
        description="Loan, credit, banking, wallet, or payment services.",
        keywords=(
            "loan", "lending", "credit scor", "disbursement", "repayment",
            "interest rate", "apr", "borrow", "debt collection", "overdue",
            "bank account", "emi", "underwrit", "nbfc", "kyc", "mortgage",
        ),
        url_hints=("loan", "credit", "lend", "cash", "pay", "bank", "fin", "wallet", "borrow"),
        expected_categories=frozenset(),
        elevated_categories=frozenset({
            "Contact List Access",
            "Location Tracking",
            "Camera & Microphone Access",
            "Auto-Debit & Financial Penalties",
            "Biometric Data Collection",
            "Data Selling to Third Parties",
        }),
        elevated_bonus=5,
    ),
    "communication_media": ContextProfile(
        key="communication_media",
        display_name="Video, Voice & Media",
        description="Video calling, conferencing, streaming, camera, or messaging apps.",
        keywords=(
            "video call", "video conferenc", "voice call", "livestream",
            "meeting", "webinar", "screen shar", "podcast", "photo edit",
            "camera app", "voice memo", "audio recording app",
        ),
        url_hints=("meet", "zoom", "video", "call", "chat", "stream", "camera", "voice"),
        expected_categories=frozenset({
            "Camera & Microphone Access",
        }),
        elevated_categories=frozenset({
            "Contact List Access",
            "Data Selling to Third Parties",
            "Biometric Data Collection",
        }),
        elevated_bonus=4,
    ),
    "navigation_maps": ContextProfile(
        key="navigation_maps",
        display_name="Maps, Travel & Delivery",
        description="Navigation, ride-hailing, travel booking, or delivery services.",
        keywords=(
            "navigation", "turn-by-turn", "ride-hail", "rideshare", "driver",
            "delivery", "pickup", "drop-off", "route optimization", "maps",
            "fleet", "courier", "gps navigation",
        ),
        url_hints=("map", "uber", "lyft", "ride", "nav", "travel", "delivery", "trip"),
        expected_categories=frozenset({
            "Location Tracking",
        }),
        elevated_categories=frozenset({
            "Contact List Access",
            "Camera & Microphone Access",
            "Biometric Data Collection",
        }),
        elevated_bonus=4,
    ),
    "health_fitness": ContextProfile(
        key="health_fitness",
        display_name="Health & Wellness",
        description="Medical, telehealth, fitness, or mental health services.",
        keywords=(
            "health", "medical", "patient", "hipaa", "telehealth", "diagnosis",
            "prescription", "symptom", "fitness", "workout", "biometric",
            "heart rate", "mental health", "clinic", "hospital",
        ),
        url_hints=("health", "med", "fit", "care", "clinic", "wellness", "pharma"),
        expected_categories=frozenset(),
        elevated_categories=frozenset({
            "Data Selling to Third Parties",
            "Cross-Device Tracking",
            "Location Tracking",
            "Indefinite Data Retention",
            "Biometric Data Collection",
        }),
        elevated_bonus=6,
    ),
    "ecommerce": ContextProfile(
        key="ecommerce",
        display_name="E-Commerce & Retail",
        description="Online shopping, marketplace, or subscription store.",
        keywords=(
            "checkout", "shipping address", "order fulfillment", "shopping cart",
            "merchant", "refund policy", "marketplace", "purchase", "seller",
            "retail", "return policy", "ecommerce", "e-commerce",
        ),
        url_hints=("shop", "store", "cart", "buy", "market", "mall", "retail", "amazon"),
        expected_categories=frozenset(),
        elevated_categories=frozenset({
            "Contact List Access",
            "Camera & Microphone Access",
            "Biometric Data Collection",
        }),
        elevated_bonus=5,
    ),
    "social_media": ContextProfile(
        key="social_media",
        display_name="Social Media & Community",
        description="Social networking, forums, creator, or content-sharing platforms.",
        keywords=(
            "social network", "news feed", "followers", "user-generated content",
            "direct message", "public profile", "community guidelines",
            "posting content", "livestream", "hashtags",
        ),
        url_hints=("social", "feed", "community", "forum", "reddit", "insta", "tiktok", "x.com"),
        expected_categories=frozenset({
            "Camera & Microphone Access",
        }),
        elevated_categories=frozenset({
            "Data Selling to Third Parties",
            "Cross-Device Tracking",
            "Biometric Data Collection",
            "Children's Data Collection",
        }),
        elevated_bonus=5,
    ),
    "productivity_saas": ContextProfile(
        key="productivity_saas",
        display_name="Productivity & SaaS",
        description="Task management, docs, developer tools, cloud storage, or B2B software.",
        keywords=(
            "productivity", "task management", "workspace", "team collaboration",
            "saas", "project management", "cloud software", "api key",
            "enterprise", "workflow", "notes", "documents", "spreadsheet",
        ),
        url_hints=("docs", "cloud", "app", "work", "notion", "slack", "github", "saas"),
        expected_categories=frozenset(),
        elevated_categories=frozenset({
            "Contact List Access",
            "Location Tracking",
            "Biometric Data Collection",
            "Data Selling to Third Parties",
        }),
        elevated_bonus=5,
    ),
    "general": ContextProfile(
        key="general",
        display_name="General Web / App",
        description="Standard consumer website or utility application.",
        keywords=(),
        url_hints=(),
        expected_categories=frozenset(),
        elevated_categories=frozenset(),
        elevated_bonus=0,
    ),
}


def list_context_options() -> list[dict[str, str]]:
    """Return context options for frontend dropdowns."""
    return [
        {"key": p.key, "label": p.display_name, "description": p.description}
        for p in CONTEXT_PROFILES.values()
    ]


def detect_context(text: str, url: str | None = None, override: str | None = None) -> ContextProfile:
    """Detect the most likely ContextProfile for a policy document."""
    if override and override in CONTEXT_PROFILES:
        return CONTEXT_PROFILES[override]

    url_lower = (url or "").lower()
    text_sample = (text or "")[:12000].lower()

    best_key = "general"
    best_score = 0

    for key, profile in CONTEXT_PROFILES.items():
        if key == "general":
            continue

        score = 0
        # URL hints carry strong weight (avoid short false hits by matching token boundaries where possible)
        for hint in profile.url_hints:
            if re.search(rf"(?:^|[^a-z0-9]){re.escape(hint)}", url_lower):
                score += 4

        # Keyword hits in policy text
        for kw in profile.keywords:
            hits = len(re.findall(re.escape(kw), text_sample))
            if hits:
                score += min(hits, 3) * 2

        if score > best_score:
            best_score = score
            best_key = key

    # Require minimum confidence so arbitrary pages stay "general"
    if best_score < 4:
        return CONTEXT_PROFILES["general"]

    return CONTEXT_PROFILES[best_key]


# Rules that represent low-risk / standard disclosures and must NOT be upgraded to CRITICAL by context
_NON_ESCALATING_RULE_IDS = frozenset({
    "DATA_SELL_002",  # Anonymized / aggregated data sharing
    "DATA_SELL_006",  # Legal / government / court-order disclosure
    "WAIVER_003",     # Standard limitation of liability
    "CHILD_002",      # Positive COPPA safeguard
})


def evaluate_clause_context(
    category: str,
    base_severity: str,
    matched_text: str,
    profile: ContextProfile,
    rule_id: str = "",
) -> tuple[str, str, bool]:
    """Adjust a single clause's severity based on app context.

    Returns (adjusted_severity, context_note, severity_adjusted).
    """
    matched_lower = matched_text.lower()

    # Never escalate standard/low-risk transparency disclosures to Critical
    if rule_id in _NON_ESCALATING_RULE_IDS:
        return base_severity, "", False

    # Even on video/maps apps, *background* / *continuous* / *without consent* tracking stays RED
    severe_qualifier = any(
        w in matched_lower
        for w in ("background", "continuous", "persistent", "without", "always-on", "secretly")
    )

    if category in profile.expected_categories and not severe_qualifier:
        if base_severity == "yellow":
            return (
                "green",
                f"Proportionate for {profile.display_name} apps when used actively.",
                True,
            )
        if base_severity == "red":
            return (
                "yellow",
                f"Core permission for {profile.display_name}, though verify scope & opt-outs.",
                True,
            )

    if category in profile.elevated_categories:
        if base_severity == "yellow":
            return (
                "red",
                f"Disproportionate risk for a {profile.display_name} service.",
                True,
            )
        if base_severity == "red":
            return (
                "red",
                f"High-severity red flag for {profile.display_name} services.",
                False,
            )

    return base_severity, "", False
