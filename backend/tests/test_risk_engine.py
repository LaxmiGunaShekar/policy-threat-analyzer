"""Integration tests for the context-aware RiskAnalyzer engine."""

import os
import pytest
from app.engine.risk_engine import RiskAnalyzer
from app.models.schemas import RiskReport


SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "sample_policies")


@pytest.fixture
def analyzer():
    return RiskAnalyzer()


@pytest.fixture
def predatory_policy():
    with open(os.path.join(SAMPLE_DIR, "predatory_loan_app.txt"), "r", encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def benign_policy():
    with open(os.path.join(SAMPLE_DIR, "benign_app.txt"), "r", encoding="utf-8") as f:
        return f.read()


class TestRiskAnalyzerBasic:
    def test_empty_text(self, analyzer):
        report = analyzer.analyze("")
        assert report.total_matches == 0
        assert report.overall_risk_score == 0
        assert report.risk_level == "safe"

    def test_whitespace_only(self, analyzer):
        report = analyzer.analyze("   \n\t   ")
        assert report.total_matches == 0
        assert report.overall_risk_score == 0

    def test_clean_text(self, analyzer):
        report = analyzer.analyze("This is a simple sentence with no policy language.")
        assert report.total_matches == 0
        assert report.overall_risk_score == 0
        assert report.risk_level == "safe"
        assert report.policy_warning != ""

    def test_report_structure(self, analyzer):
        report = analyzer.analyze("We may share your personal data with third-party advertisers.")
        assert isinstance(report, RiskReport)
        assert hasattr(report, "app_context")
        assert hasattr(report, "compliance_checks")
        assert hasattr(report, "negated_clauses_skipped")


class TestPredatoryPolicy:
    def test_predatory_detected_as_lending_finance(self, analyzer, predatory_policy):
        report = analyzer.analyze(predatory_policy)
        assert report.app_context == "lending_finance"

    def test_predatory_score_is_dangerous(self, analyzer, predatory_policy):
        report = analyzer.analyze(predatory_policy)
        assert report.overall_risk_score > 55
        assert report.risk_level == "dangerous"

    def test_predatory_has_red_flags(self, analyzer, predatory_policy):
        report = analyzer.analyze(predatory_policy)
        assert report.severity_counts.red >= 5

    def test_predatory_detects_key_categories(self, analyzer, predatory_policy):
        report = analyzer.analyze(predatory_policy)
        categories = {m.category for m in report.matches}
        assert "Contact List Access" in categories
        assert "Data Selling to Third Parties" in categories
        assert "Auto-Debit & Financial Penalties" in categories

    def test_predatory_has_summary(self, analyzer, predatory_policy):
        report = analyzer.analyze(predatory_policy)
        assert len(report.summary) > 50
        assert "dangerous" in report.summary.lower() or "critical" in report.summary.lower()


class TestBenignPolicy:
    def test_benign_score_is_safe_and_low(self, analyzer, benign_policy):
        report = analyzer.analyze(benign_policy)
        assert report.overall_risk_score <= 25
        assert report.risk_level == "safe"
        assert report.severity_counts.red == 0

    def test_benign_does_not_false_flag_user_deletion(self, analyzer, benign_policy):
        report = analyzer.analyze(benign_policy)
        term_matches = [m for m in report.matches if m.rule_id == "TERM_001"]
        assert term_matches == [], f"Unexpected TERM_001 false positive: {term_matches}"

    def test_benign_compliance_checks_high(self, analyzer, benign_policy):
        report = analyzer.analyze(benign_policy)
        passed = sum(1 for c in report.compliance_checks if c.present)
        assert passed >= 6, f"Expected >= 6 protections found in benign policy, got {passed}"


class TestNegationAndContext:
    def test_negated_data_selling_skipped(self, analyzer):
        text = "We do not sell or share your personal data with third-party advertisers."
        report = analyzer.analyze(text)
        sell_matches = [m for m in report.matches if m.category == "Data Selling to Third Parties"]
        assert sell_matches == []
        assert report.negated_clauses_skipped >= 1

    def test_negated_with_contrast_still_flagged(self, analyzer):
        text = "We do not sell your data directly, however we share your personal data with third-party advertisers."
        report = analyzer.analyze(text)
        assert any(m.category == "Data Selling to Third Parties" for m in report.matches)

    def test_context_downgrades_camera_for_video_app(self, analyzer):
        text = "We may access your camera and microphone during meetings and video calls."
        report = analyzer.analyze(text, context_override="communication_media")
        cam_matches = [m for m in report.matches if m.category == "Camera & Microphone Access"]
        assert cam_matches
        assert all(m.severity == "green" and m.severity_adjusted for m in cam_matches)

    def test_context_upgrades_camera_for_lending_app(self, analyzer):
        text = "We may access your camera and microphone for identity checks."
        report = analyzer.analyze(text, context_override="lending_finance")
        cam_matches = [m for m in report.matches if m.category == "Camera & Microphone Access"]
        assert cam_matches
        assert all(m.severity == "red" for m in cam_matches)

    def test_background_audio_stays_red_even_on_video_app(self, analyzer):
        text = "We may record your microphone audio continuously in the background without notice."
        report = analyzer.analyze(text, context_override="communication_media")
        assert any(m.severity == "red" for m in report.matches)

    def test_anonymized_data_not_escalated_on_lending_app(self, analyzer):
        text = "We may share aggregated or de-identified data with research partners."
        report = analyzer.analyze(text, context_override="lending_finance")
        ds2 = [m for m in report.matches if m.rule_id == "DATA_SELL_002"]
        assert ds2
        assert all(m.severity == "yellow" and not m.severity_adjusted for m in ds2)


class TestScoring:
    def test_score_capped_at_100(self, analyzer):
        heavy_text = " ".join([
            "We share your personal data with third-party advertisers.",
            "We access your contact list and phone book.",
            "We read your call log and SMS messages.",
            "We may contact your friends and family.",
            "Automatic debit from your bank account.",
            "Additional processing fees apply.",
            "Late fees of up to 50% will be charged.",
            "Continuous location tracking in background.",
            "We record your microphone audio in background.",
            "We retain your data indefinitely.",
            "You waive your right to class-action lawsuit.",
            "Mandatory binding arbitration only.",
            "We collect biometric fingerprint data.",
        ])
        report = analyzer.analyze(heavy_text)
        assert report.overall_risk_score == 100

    def test_single_red_scores_20(self, analyzer):
        text = "You authorize automatic debit from your bank account."
        report = analyzer.analyze(text, context_override="general")
        red_matches = [m for m in report.matches if m.severity == "red"]
        assert len(red_matches) == 1
        assert report.overall_risk_score == 20
