
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.db.database import initialize_database


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create an isolated test database and API client."""

    database_path = tmp_path / "test_recallx.db"

    monkeypatch.setenv(
        "DATABASE_PATH",
        str(database_path),
    )

    initialize_database()

    return TestClient(app)


def test_get_companies_returns_200(client):
    """The companies endpoint should return HTTP 200."""

    response = client.get("/api/v1/companies")

    assert response.status_code == 200


def test_get_companies_returns_both_approved_companies(client):
    """Only TechNova and CloudWorks should be returned."""

    response = client.get("/api/v1/companies")

    assert response.status_code == 200

    data = response.json()

    assert "items" in data

    companies = data["items"]

    company_ids = {
        company["id"]
        for company in companies
    }

    assert company_ids == {
        "technova",
        "cloudworks",
    }


def test_company_details_are_complete(client):
    """Every company should have an ID, name and description."""

    response = client.get("/api/v1/companies")

    assert response.status_code == 200

    for company in response.json()["items"]:
        assert company["id"]
        assert company["name"]
        assert company["description"]


def test_company_database_failure_returns_500(
    client,
    monkeypatch,
):
    """Database failures should produce a safe error response."""

    from backend.app.api.routes import companies

    def failing_connection():
        raise RuntimeError("Simulated database failure")

    monkeypatch.setattr(
        companies,
        "get_connection",
        failing_connection,
    )

    response = client.get("/api/v1/companies")

    assert response.status_code == 500

    assert response.json() == {
        "detail": "Could not retrieve companies."
    }
