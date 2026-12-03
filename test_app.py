import pytest
from app import app
from triage import detect_red_flags


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"MediGuide" in response.data


def test_privacy_page(client):
    response = client.get("/privacy")
    assert response.status_code == 200
    assert b"Privacy Policy" in response.data


def test_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "success"


def test_medicines_endpoint(client):
    response = client.get("/api/medicines")
    assert response.status_code == 200
    data = response.get_json()
    assert "medicines" in data
    assert len(data["medicines"]) > 0


def test_emergency_triage():
    result = detect_red_flags("I have crushing chest pain and shortness of breath")
    assert result["triage_level"] == "emergency"
    assert len(result["signals"]) > 0


def test_caution_triage():
    result = detect_red_flags("I have a mild fever")
    assert result["triage_level"] == "caution"


def test_cors_headers_for_capacitor(client):
    response = client.get(
        "/api/health",
        headers={"Origin": "capacitor://localhost"}
    )
    assert response.status_code == 200
    assert response.headers.get("Access-Control-Allow-Origin") == "capacitor://localhost"
    assert response.headers.get("Access-Control-Allow-Credentials") == "true"


def test_mobile_session_token_caution_flow(client):
    # Step 1: start caution assessment with mobile client header
    r1 = client.post(
        "/api/chat",
        json={"message": "I have a mild fever"},
        headers={"X-Mobile-Client": "1"}
    )
    assert r1.status_code == 200
    d1 = r1.get_json()
    assert d1["triage_level"] == "caution"
    assert d1["assessment_active"] is True
    token = d1.get("session_token")
    assert token

    # Step 2: continue assessment using returned session_token (no cookies needed)
    r2 = client.post(
        "/api/chat",
        json={"message": "Started today"},
        headers={"X-Session-Token": token}
    )
    assert r2.status_code == 200
    d2 = r2.get_json()
    assert d2["triage_level"] == "caution"
    assert d2["assessment_active"] is True
    assert d2.get("session_token")

