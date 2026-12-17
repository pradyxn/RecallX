
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.db.database import initialize_database
from backend.app.schemas.api import CreateIncidentRequest
from backend.app.services.incident_service import IncidentService


class FakePrivacyScanner:
    """Test-only scanner. Never used in production."""

    def sanitize(self, text):
        return SimpleNamespace(
            sanitized_text=text,
            redactions_by_type={},
            total_redactions=0,
        )


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = tmp_path / "test_recallx.db"

    monkeypatch.setenv(
        "DATABASE_PATH",
        str(database_path),
    )

    initialize_database()

    return TestClient(app)


def create_test_incident(company_id="technova"):
    request = CreateIncidentRequest(
        company_id=company_id,
        title="Database connection timeout",
        service_name="Order Service",
        environment="production",
        source_type="manual",
        content="Database connections are timing out.",
    )

    service = IncidentService(
        privacy_scanner=FakePrivacyScanner()
    )

    return service.create_incident(request)


def test_get_nonexistent_incident_returns_404(client):
    response = client.get(
        "/api/v1/incidents/nonexistent-id"
    )

    assert response.status_code == 404


def test_get_incident_details_returns_saved_incident(client):
    created = create_test_incident()

    response = client.get(
        f"/api/v1/incidents/{created.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["incident"]["id"] == created.id
    assert data["incident"]["company_id"] == "technova"
    assert data["incident"]["title"] == "Database connection timeout"
    assert data["incident"]["status"] == "submitted"

    assert data["analysis"] is None
    assert data["recommendations"] == []
    assert data["feedback"] == []


def test_company_history_returns_200(client):
    response = client.get(
        "/api/v1/companies/technova/incidents"
    )

    assert response.status_code == 200
    assert "items" in response.json()


def test_company_history_returns_saved_incident(client):
    created = create_test_incident("technova")

    response = client.get(
        "/api/v1/companies/technova/incidents"
    )

    assert response.status_code == 200

    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["id"] == created.id
    assert items[0]["company_id"] == "technova"


def test_company_history_is_isolated(client):
    technova_incident = create_test_incident("technova")
    cloudworks_incident = create_test_incident("cloudworks")

    technova_response = client.get(
        "/api/v1/companies/technova/incidents"
    )

    cloudworks_response = client.get(
        "/api/v1/companies/cloudworks/incidents"
    )

    assert technova_response.status_code == 200
    assert cloudworks_response.status_code == 200

    technova_ids = {
        item["id"]
        for item in technova_response.json()["items"]
    }

    cloudworks_ids = {
        item["id"]
        for item in cloudworks_response.json()["items"]
    }

    assert technova_incident.id in technova_ids
    assert cloudworks_incident.id in cloudworks_ids

    assert cloudworks_incident.id not in technova_ids
    assert technova_incident.id not in cloudworks_ids


def test_company_history_rejects_unknown_company(client):
    response = client.get(
        "/api/v1/companies/unknown/incidents"
    )

    assert response.status_code == 400


@pytest.mark.parametrize("limit", [0, 101, -1])
def test_company_history_rejects_invalid_limit(client, limit):
    response = client.get(
        "/api/v1/companies/technova/incidents",
        params={"limit": limit},
    )

    assert response.status_code == 422


def test_company_history_respects_limit(client):
    create_test_incident("technova")
    create_test_incident("technova")

    response = client.get(
        "/api/v1/companies/technova/incidents",
        params={"limit": 1},
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
