
from fastapi.testclient import TestClient

from backend.app.main import app


def test_health_endpoint_returns_200():
    client = TestClient(app)

    response = client.get("/healthz")

    assert response.status_code == 200


def test_health_endpoint_returns_expected_response():
    client = TestClient(app)

    response = client.get("/healthz")

    assert response.json() == {
        "status": "ok",
        "version": "1.0.0",
    }


def test_health_endpoint_is_available_without_api_keys():
    client = TestClient(app)

    response = client.get("/healthz")

    assert response.status_code == 200
