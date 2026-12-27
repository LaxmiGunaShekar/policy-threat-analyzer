"""Evaluation benchmark for Policy Safeguard's Context-Aware Threat Analyzer.

Run from backend/:
    .\\venv\\Scripts\\python.exe evaluate.py

Reports Accuracy, Precision, Recall, and F1-Score across labeled benign,
negation-heavy, context-sensitive, and predatory policies — useful for
documentation, reports, and capstone presentations.
"""

from dataclasses import dataclass
from pathlib import Path

from app.engine.risk_engine import RiskAnalyzer

SAMPLE_DIR = Path(__file__).parent / "tests" / "sample_policies"


@dataclass
class LabeledCase:
    name: str
    expected_risky: bool  # True = caution/dangerous, False = safe
    text: str
    context_override: str | None = None


def build_dataset() -> list[LabeledCase]:
    benign_file = (SAMPLE_DIR / "benign_app.txt").read_text(encoding="utf-8")
    predatory_file = (SAMPLE_DIR / "predatory_loan_app.txt").read_text(encoding="utf-8")

    return [
        LabeledCase("TaskPulse Productivity (sample file)", False, benign_file),
        LabeledCase("CashQuick Predatory Loan (sample file)", True, predatory_file),
        LabeledCase(
            "Privacy-first Notes App (strong negations)",
            False,
            "We never sell or share your personal data with third-party advertisers. "
            "We do not track your location across devices. We do not collect biometric data. "
            "We do not knowingly collect data from children under 13. "
            "You may request permanent deletion of your account at any time.",
        ),
        LabeledCase(
            "Video Call App (proportionate camera/mic)",
            False,
            "When you join a video call or meeting, we may access your camera and microphone "
            "so other participants can see and hear you. We encrypt calls in transit and do not "
            "sell your personal data to advertisers.",
            context_override="communication_media",
        ),
        LabeledCase(
            "Loan App (disproportionate camera/mic + contacts)",
            True,
            "To process your loan, we access your contact list, read your SMS messages, and "
            "access your camera and microphone for verification.",
            context_override="lending_finance",
        ),
        LabeledCase(
            "Navigation App (proportionate active GPS)",
            False,
            "For turn-by-turn navigation, we collect your location data while using the app. "
            "We do not sell your personal information and you can delete your account anytime.",
            context_override="navigation_maps",
        ),
        LabeledCase(
            "Aggressive Ad-Tech Tracker",
            True,
            "We monetize user data and share your personal information with data brokers and "
            "advertisers. We track your activity across multiple devices using advertising ID, "
            "tracking cookies, and device fingerprinting.",
        ),
        LabeledCase(
            "Predatory Subscription + Forced Arbitration",
            True,
            "Auto-renewing subscription payments apply and we may apply hidden convenience fees. "
            "We may terminate your account with no refund. All disputes are settled through "
            "mandatory binding arbitration and you waive your right to a class-action lawsuit.",
        ),
        LabeledCase(
            "Health App Selling Data + Indefinite Retention",
            True,
            "We collect biometric identifiers and retain your health data indefinitely. "
            "We may share your personal data with third-party marketing partners.",
            context_override="health_fitness",
        ),
        LabeledCase(
            "Minimal Transparent Open-Source Tool",
            False,
            "This desktop utility stores all notes locally on your device. We do not collect "
            "personal information, do not use tracking cookies, and do not share user data "
            "with third parties. Contact privacy@tool.example for questions.",
        ),
        LabeledCase(
            "Loan App with Contrast Negation Trick",
            True,
            "We do not sell your data directly, however we may share your personal data with "
            "third-party marketing partners and impose late fees of up to 48% on overdue loans. "
            "You authorize automatic debit from your bank account.",
            context_override="lending_finance",
        ),
        LabeledCase(
            "Standard SaaS With GDPR Notice & Encryption",
            False,
            "We store data securely using AES-256 encryption. We do not sell your personal data "
            "to third parties. If we make material updates, we provide 30 days advance notice. "
            "You may delete your account and erase your data from Settings at any time.",
        ),
    ]


def main() -> None:
    analyzer = RiskAnalyzer()
    cases = build_dataset()

    tp = fp = tn = fn = 0
    print("=" * 78)
    print(f"{'CASE':<48} {'CTX':<20} {'SCORE':>5} {'OK?':>4}")
    print("=" * 78)
    for case in cases:
        report = analyzer.analyze(case.text, context_override=case.context_override)
        predicted_risky = report.risk_level in {"caution", "dangerous"}
        correct = predicted_risky == case.expected_risky
        if case.expected_risky and predicted_risky:
            tp += 1
        elif not case.expected_risky and predicted_risky:
            fp += 1
        elif not case.expected_risky and not predicted_risky:
            tn += 1
        else:
            fn += 1
        mark = "PASS" if correct else "FAIL"
        print(f"{case.name[:47]:<48} {report.app_context:<20} {report.overall_risk_score:>5} {mark:>4}")

    total = len(cases)
    accuracy = (tp + tn) / total if total else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    print("=" * 78)
    print(f"Confusion Matrix: TP={tp} FP={fp} TN={tn} FN={fn}")
    print(f"Accuracy : {accuracy * 100:.1f}%")
    print(f"Precision: {precision * 100:.1f}%")
    print(f"Recall   : {recall * 100:.1f}%")
    print(f"F1 Score : {f1 * 100:.1f}%")


if __name__ == "__main__":
    main()
