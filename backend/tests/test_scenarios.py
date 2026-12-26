"""Automated pytest suite verifying all 7 required scenarios + privacy, RAG, and RBAC rules."""
import os
import sys
from pathlib import Path

# Ensure backend app is importable and use isolated test SQLite DB
BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

TEST_DB_PATH = BACKEND_ROOT / "test_civic_grievance.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["FORCE_SIMULATED_AI"] = "true"
os.environ["ALLOW_SQLITE_FALLBACK"] = "true"

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except Exception:
            pass


def _login(client: TestClient, email: str, password: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_disclaimer(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert "NOT affiliated" in body["disclaimer"]
    assert body["database"]["reachable"] is True
    assert body["ai"]["mode"] in ("simulated", "gemini", "simulated_fallback")


def test_scenario_1_normal_pothole_complaint(client: TestClient):
    """Scenario 1: Normal pothole complaint routed to Roads & Infrastructure via 6 LangGraph agents."""
    headers = _login(client, "citizen@civicops.demo", "Citizen@123")
    r = client.post(
        "/api/complaints",
        headers=headers,
        data={
            "title": "Deep pothole near Oak Avenue bus stop",
            "description": "There is a wide pothole on Oak Avenue right opposite the central bus stop causing bikes to wobble.",
            "location_text": "Oak Avenue Bus Stop",
            "ward": "Ward 3 - Oak Nagar",
            "language": "en",
            "category": "auto",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["needs_clarification"] is False
    c = body["complaint"]
    assert c["complaint_code"].startswith("GRV-")
    assert c["category"] == "potholes"
    assert c["department_name"] == "Roads & Infrastructure"
    assert len(body["agent_logs"]) == 6

    # Track publicly by code
    track = client.get(f"/api/complaints/track/{c['complaint_code']}")
    assert track.status_code == 200
    assert track.json()["department_name"] == "Roads & Infrastructure"


def test_scenario_2_duplicate_complaint(client: TestClient):
    """Scenario 2: Repeated complaint in same category/location flagged as potential duplicate."""
    headers = _login(client, "priya@civicops.demo", "Citizen@123")
    r = client.post(
        "/api/complaints",
        headers=headers,
        data={
            "title": "Pothole near Indiranagar 100ft Road metro signal",
            "description": "A very deep pothole about 2 feet wide near Indiranagar 100ft Road traffic signal Metro Pillar 42 causing two-wheelers to skid.",
            "location_text": "100ft Road near Metro Signal, Indiranagar",
            "ward": "Ward 12 - Indiranagar",
            "language": "en",
            "category": "auto",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    c = body["complaint"]
    assert c["is_duplicate"] is True
    assert c["human_approval_required"] is True
    assert c["duplicate_of_code"] == "GRV-2026-1001"


def test_scenario_3_missing_information_asks_clarification(client: TestClient):
    """Scenario 3: Complaint missing location triggers polite clarification instead of inventing data."""
    headers = _login(client, "citizen@civicops.demo", "Citizen@123")
    r = client.post(
        "/api/complaints",
        headers=headers,
        data={
            "title": "",
            "description": "Garbage is overflowing and smelling bad",
            "location_text": "",
            "ward": "",
            "language": "en",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["needs_clarification"] is True
    assert len(body["questions"]) >= 1


def test_scenario_4_invalid_complaint_input_and_pii_guard(client: TestClient):
    """Scenario 4: Gibberish input rejected; Aadhaar/PAN/OTP automatically redacted & warned."""
    headers = _login(client, "citizen@civicops.demo", "Citizen@123")
    bad = client.post(
        "/api/complaints",
        headers=headers,
        data={"description": "aaaa", "location_text": "Main Rd"},
    )
    assert bad.status_code == 400

    # PII redaction check
    pii = client.post(
        "/api/complaints",
        headers=headers,
        data={
            "description": "Streetlight is broken near Gandhi Chowk park. My Aadhaar 1234 5678 9012 and OTP: 482910.",
            "location_text": "Gandhi Chowk Park",
            "language": "en",
        },
    )
    assert pii.status_code == 201, pii.text
    body = pii.json()
    assert body["pii_warning"] is True
    assert "1234 5678 9012" not in body["complaint"]["description"]
    assert "482910" not in body["complaint"]["description"]


def test_scenario_5_high_priority_critical_complaint(client: TestClient):
    """Scenario 5: Critical electrical hazard assigned critical priority, <=6h SLA, and human approval."""
    headers = _login(client, "citizen@civicops.demo", "Citizen@123")
    r = client.post(
        "/api/complaints",
        headers=headers,
        data={
            "title": "Exposed live wire sparking from street pole",
            "description": "An exposed live wire is sparking dangerously from a fallen electric pole near City Hospital gate.",
            "location_text": "City Hospital Main Gate",
            "ward": "Ward 4 - Civil Lines",
            "language": "en",
        },
    )
    assert r.status_code == 201, r.text
    c = r.json()["complaint"]
    assert c["priority"] == "critical"
    assert c["sla_hours"] <= 6
    assert c["human_approval_required"] is True
    assert c["department_name"] == "Street Lighting & Electrical"


def test_scenario_6_ai_and_db_failure_resilience(client: TestClient):
    """Scenario 6: Simulated AI outage falls back cleanly; DB outage returns clean 503."""
    headers = _login(client, "citizen@civicops.demo", "Citizen@123")

    settings.SIMULATE_AI_FAILURE = True
    try:
        r = client.post(
            "/api/complaints",
            headers=headers,
            data={
                "description": "Water pipeline leaking continuously on Elm Street near Temple.",
                "location_text": "Elm Street near Temple",
                "language": "en",
            },
        )
        assert r.status_code == 201, r.text
        assert r.json()["ai_mode"] == "simulated_fallback"
    finally:
        settings.SIMULATE_AI_FAILURE = False

    settings.SIMULATE_DB_FAILURE = True
    try:
        db_fail = client.get("/api/complaints/departments")
        assert db_fail.status_code == 503
    finally:
        settings.SIMULATE_DB_FAILURE = False


def test_scenario_7_unauthorized_dashboard_access_and_resolution_gate(client: TestClient):
    """Scenario 7: Unauthenticated -> 401; Citizen accessing admin -> 403; Resolve without confirmation -> 400."""
    # Unauthenticated
    assert client.get("/api/admin/overview").status_code == 401
    assert client.get("/api/analytics/summary").status_code == 401

    # Citizen role denied admin endpoints
    cit_headers = _login(client, "citizen@civicops.demo", "Citizen@123")
    assert client.get("/api/admin/overview", headers=cit_headers).status_code == 403
    assert client.get("/api/admin/complaints", headers=cit_headers).status_code == 403
    assert client.get("/api/analytics/summary", headers=cit_headers).status_code == 403

    # Admin succeeds
    adm_headers = _login(client, "admin@civicops.demo", "Admin@123")
    ov = client.get("/api/admin/overview", headers=adm_headers)
    assert ov.status_code == 200
    assert ov.json()["total_complaints"] >= 7

    # Resolution gate: cannot resolve without explicit confirm_resolution=true
    comps = client.get("/api/admin/complaints", headers=adm_headers).json()["items"]
    target_id = comps[0]["id"]
    blocked = client.post(
        f"/api/admin/complaints/{target_id}/status",
        headers=adm_headers,
        json={"new_status": "resolved", "remarks": "Attempting without confirm"},
    )
    assert blocked.status_code == 400

    # Bilingual Hindi chatbot conversation memory test
    chat1 = client.post(
        "/api/chat/message",
        json={"message": "मेरे इलाके में कचरा बहुत जमा है और बदबू आ रही है", "language": "hi"},
    )
    assert chat1.status_code == 200
    sid = chat1.json()["session_id"]
    assert chat1.json()["draft"]["ready_to_submit"] is False

    chat2 = client.post(
        "/api/chat/message",
        json={"session_id": sid, "message": "नेहरू नगर मार्केट के पास, वार्ड 5", "language": "hi"},
    )
    assert chat2.status_code == 200
    assert chat2.json()["draft"]["ready_to_submit"] is True
