from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "3.0.0"


def test_contexts_endpoint():
    response = client.get("/contexts")
    assert response.status_code == 200
    keys = {c["key"] for c in response.json()["contexts"]}
    assert "lending_finance" in keys
    assert "communication_media" in keys
    assert "general" in keys


def test_analyze_endpoint_empty():
    response = client.post("/analyze", json={"text": ""})
    assert response.status_code == 200
    data = response.json()
    assert data["total_matches"] == 0
    assert data["overall_risk_score"] == 0
    assert data["risk_level"] == "safe"


def test_analyze_endpoint_predatory():
    predatory_text = (
        "We share your personal data with third-party advertisers. "
        "Automatic debit from your bank account. "
        "We track your continuous location."
    )
    response = client.post("/analyze", json={"text": predatory_text})
    assert response.status_code == 200
    data = response.json()
    assert data["total_matches"] >= 2
    assert data["overall_risk_score"] > 0
    assert data["risk_level"] in ["caution", "dangerous"]
    assert "compliance_checks" in data


def test_analyze_endpoint_context_override():
    text = "We may access your camera and microphone for active calls."
    comm = client.post("/analyze", json={"text": text, "context_override": "communication_media"}).json()
    loan = client.post("/analyze", json={"text": text, "context_override": "lending_finance"}).json()
    assert loan["overall_risk_score"] > comm["overall_risk_score"]
    assert comm["app_context"] == "communication_media"
    assert loan["app_context"] == "lending_finance"


def test_analyze_endpoint_invalid_payload():
    response = client.post("/analyze", json={"wrong_key": "some text"})
    assert response.status_code == 422


def test_ai_summary_does_not_fake_safe_when_unavailable():
    predatory = "We sell your personal data to third-party brokers and access your contact list."
    with patch("app.engine.ai_service._call_gemini", return_value=(None, "Missing API key")):
        resp = client.post("/ai-summary", json={"text": predatory})
    assert resp.status_code == 200
    data = resp.json()
    assert data["source"] == "unavailable"
    assert data["verdict"] == "unknown"
    assert "no major red flags" not in data["summary"].lower()
    assert data["error"] == "Missing API key"


def test_ai_summary_structured_json_parse():
    fake_json = """```json
    {
      "verdict": "dangerous",
      "tldr": "This loan app collects contacts and sells personal data.",
      "top_red_flags": ["Contact scraping", "Data selling"],
      "missing_protections": ["No deletion process"],
      "good_signs": []
    }
    ```"""
    with patch("app.engine.ai_service._call_gemini", return_value=(fake_json, None)):
        resp = client.post("/ai-summary", json={"text": "We sell your personal data to data brokers."})
    assert resp.status_code == 200
    data = resp.json()
    assert data["source"] == "gemini"
    assert data["verdict"] == "dangerous"
    assert "Contact scraping" in data["top_red_flags"]


def test_ask_endpoint_unavailable():
    with patch("app.engine.ai_service._call_gemini", return_value=(None, "Offline")):
        resp = client.post("/ask", json={"text": "We encrypt all data.", "question": "Do you encrypt data?"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["source"] == "unavailable"
    assert data["error"] == "Offline"


def test_ask_endpoint_empty_question():
    resp = client.post("/ask", json={"text": "Some policy text.", "question": "   "})
    assert resp.status_code == 200
    assert resp.json()["source"] == "unavailable"
