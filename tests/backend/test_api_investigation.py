
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.routes.incidents import get_incident_service
from backend.app.db.database import initialize_database
from backend.app.schemas.api import (
    CreateIncidentRequest,
    AnalysisResponse,
)
from backend.app.services.incident_service import IncidentService
from backend.app.services.groq_engine import (
    InvestigationDraft,
    RecommendationDraft,
)


# --------------------------------------------------
# TEST-ONLY PRIVACY SCANNER
# --------------------------------------------------

class FakePrivacyScanner:
    def sanitize(self, text):
        return SimpleNamespace(
            sanitized_text=text,
            redactions_by_type={},
            total_redactions=0,
        )


# --------------------------------------------------
# FAKE GROQ ENGINE
# --------------------------------------------------

class FakeGroqEngine:

    def __init__(self, should_fail=False):
        self.should_fail = should_fail
        self.received_memories = None

    def analyze_investigation(
        self,
        sanitized_content,
        title,
        service_name,
        environment,
        recalled_memories,
    ):
        if self.should_fail:
            raise RuntimeError("Simulated Groq failure")

        self.received_memories = recalled_memories

        return InvestigationDraft(
            analysis=AnalysisResponse(
                category="database",
                severity="high",
                possible_causes=[],
                investigation_steps=[
                    "Check database connection pool usage.",
                    "Inspect database connectivity.",
                ],
                root_cause_status="unconfirmed",
            ),
            recommendations=[
                RecommendationDraft(
                    title="Inspect connection pool",
                    action="Check active and idle database connections.",
                    rationale="Connection pool exhaustion may cause timeouts.",
                    source_memory_ids=[
                        memory["id"]
                        for memory in recalled_memories
                    ],
                )
            ],
        )


# --------------------------------------------------
# FAKE HINDSIGHT MEMORY
# --------------------------------------------------

class FakeHindsightMemory:

    def __init__(self, should_fail=False):
        self.should_fail = should_fail
        self.calls = 0

    def recall(self, company_id, query, limit=5):
        self.calls += 1

        if self.should_fail:
            raise RuntimeError("Simulated Hindsight failure")

        return [
            SimpleNamespace(
                id="memory-001",
                summary="A previous database timeout was resolved by checking connection pool usage.",
                memory_type="experience",
                source_incident_id="previous-incident-001",
            )
        ]


# --------------------------------------------------
# TEST FIXTURES
# --------------------------------------------------

@pytest.fixture
def client(tmp_path, monkeypatch):

    database_path = tmp_path / "test_recallx.db"

    monkeypatch.setenv(
        "DATABASE_PATH",
        str(database_path),
    )

    initialize_database()

    app.dependency_overrides.clear()

    yield TestClient(app)

    app.dependency_overrides.clear()


@pytest.fixture
def configured_service(client):

    service = IncidentService(
        privacy_scanner=FakePrivacyScanner()
    )

    fake_groq = FakeGroqEngine()
    fake_hindsight = FakeHindsightMemory()

    service._get_groq_engine = lambda: fake_groq
    service._get_hindsight_memory = lambda: fake_hindsight

    app.dependency_overrides[get_incident_service] = (
        lambda: service
    )

    return service, fake_groq, fake_hindsight


def create_test_incident(service, company_id="technova"):

    request = CreateIncidentRequest(
        company_id=company_id,
        title="Database connection timeout",
        service_name="Order Service",
        environment="production",
        source_type="manual",
        content="Database connections are timing out.",
    )

    return service.create_incident(request)


# --------------------------------------------------
# MEMORY ON
# --------------------------------------------------

def test_investigation_with_memory_enabled(
    client,
    configured_service,
):

    service, fake_groq, fake_hindsight = configured_service

    incident = create_test_incident(service)

    response = client.post(
        f"/api/v1/incidents/{incident.id}/investigate",
        json={"memory_enabled": True},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["incident_id"] == incident.id
    assert data["memory_enabled"] is True

    assert len(data["recalled_memories"]) == 1
    assert data["recalled_memories"][0]["id"] == "memory-001"

    assert len(data["recommendations"]) == 1
    assert data["recommendations"][0]["status"] == "pending"

    assert fake_hindsight.calls == 1
    assert len(fake_groq.received_memories) == 1

    assert data["analysis"]["root_cause_status"] == "unconfirmed"


# --------------------------------------------------
# MEMORY OFF
# --------------------------------------------------

def test_investigation_with_memory_disabled(
    client,
    configured_service,
):

    service, fake_groq, fake_hindsight = configured_service

    incident = create_test_incident(service)

    response = client.post(
        f"/api/v1/incidents/{incident.id}/investigate",
        json={"memory_enabled": False},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["memory_enabled"] is False
    assert data["recalled_memories"] == []

    assert fake_hindsight.calls == 0
    assert fake_groq.received_memories == []

    assert data["analysis"]["root_cause_status"] == "unconfirmed"


# --------------------------------------------------
# UNKNOWN INCIDENT
# --------------------------------------------------

def test_investigation_of_unknown_incident_returns_404(
    client,
    configured_service,
):

    response = client.post(
        "/api/v1/incidents/unknown-incident/investigate",
        json={"memory_enabled": False},
    )

    assert response.status_code == 404


# --------------------------------------------------
# HINDSIGHT FAILURE
# --------------------------------------------------

def test_hindsight_failure_does_not_stop_investigation(
    client,
    configured_service,
):

    service, fake_groq, fake_hindsight = configured_service

    fake_hindsight.should_fail = True

    incident = create_test_incident(service)

    response = client.post(
        f"/api/v1/incidents/{incident.id}/investigate",
        json={"memory_enabled": True},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["recalled_memories"] == []
    assert len(data["warnings"]) > 0

    assert fake_hindsight.calls == 1
    assert fake_groq.received_memories == []


# --------------------------------------------------
# GROQ FAILURE
# --------------------------------------------------

def test_groq_failure_returns_502(
    client,
    configured_service,
):

    service, fake_groq, fake_hindsight = configured_service

    fake_groq.should_fail = True

    incident = create_test_incident(service)

    response = client.post(
        f"/api/v1/incidents/{incident.id}/investigate",
        json={"memory_enabled": False},
    )

    assert response.status_code == 502
    assert "detail" in response.json()


# --------------------------------------------------
# INVALID REQUEST
# --------------------------------------------------

def test_investigation_requires_memory_boolean(client):

    response = client.post(
        "/api/v1/incidents/unknown-incident/investigate",
        json={"memory_enabled": "not-a-boolean"},
    )

    assert response.status_code == 422

