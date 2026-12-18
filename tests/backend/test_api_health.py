from fastapi.testclient import TestClient

from backend.app.main import app


def test_health_endpoint_returns_200():
    client = TestClient(app)
    response = client.get("/healthz")
    assert response.status_code == 200


def test_health_endpoint_returns_component_readiness_without_secrets():
    client = TestClient(app)
    payload = client.get("/healthz").json()

    assert payload["status"] in {"ok", "degraded"}
    assert payload["version"] == "1.0.0"
    assert payload["mode"] in {"mock", "live"}
    assert payload["db"]["status"] in {"ok", "unavailable"}
    assert payload["groq"]["status"] in {"configured", "missing"}
    assert payload["hindsight"]["status"] in {"configured", "missing"}
    assert payload["checked_at"]
    assert "GROQ_API_KEY" not in str(payload)
    assert "HINDSIGHT_API_KEY" not in str(payload)


def test_health_endpoint_is_available_without_api_keys():
    client = TestClient(app)
    response = client.get("/healthz")
    assert response.status_code == 200
