
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.routes.incidents import get_incident_service
from backend.app.db.database import initialize_database, get_connection
from backend.app.schemas.api import (
    CreateIncidentRequest,
    InvestigateIncidentRequest,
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
# FAKE GROQ
# --------------------------------------------------

class FakeGroqEngine:

    def analyze_investigation(
        self,
        sanitized_content,
        title,
        service_name,
        environment,
        recalled_memories,
    ):
        return InvestigationDraft(
            analysis=AnalysisResponse(
                category="database",
                severity="high",
                possible_causes=[],
                investigation_steps=[
                    "Inspect database connections."
                ],
                root_cause_status="unconfirmed",
            ),
            recommendations=[
                RecommendationDraft(
                    title="Inspect connection pool",
                    action="Check active database connections.",
                    rationale="Connection pool exhaustion may cause timeouts.",
                    source_memory_ids=[],
                )
            ],
        )


# --------------------------------------------------
# FAKE HINDSIGHT
# --------------------------------------------------

class FakeHindsightMemory:

    def __init__(self, should_fail=False):
        self.should_fail = should_fail
        self.retention_calls = 0

    def recall(self, company_id, query, limit=5):
        return []

    def retain_feedback(self, incident, feedback, recommendation):
        self.retention_calls += 1

        if self.should_fail:
            raise RuntimeError("Simulated Hindsight failure")

        return True


# --------------------------------------------------
# FIXTURES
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
def feedback_setup(client):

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

    # Create an incident.
    incident = service.create_incident(
        CreateIncidentRequest(
            company_id="technova",
            title="Database connection timeout",
            service_name="Order Service",
            environment="production",
            source_type="manual",
            content="Database connections are timing out.",
        )
    )

    # Generate a recommendation for the incident.
    service.investigate_incident(
        incident.id,
        InvestigateIncidentRequest(memory_enabled=False),
    )

    # Read the generated recommendation.
    with get_connection() as connection:
        recommendation = connection.execute(
            """
            SELECT id
            FROM recommendations
            WHERE incident_id = ?
            """,
            (incident.id,),
        ).fetchone()

    return (
        service,
        fake_hindsight,
        incident.id,
        recommendation["id"],
    )


# --------------------------------------------------
# CONFIRMED SUCCESS
# --------------------------------------------------

def test_confirmed_success_feedback(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "confirmed_success",
            "confirmed_root_cause": "Database connection pool exhaustion",
            "resolution": "Increased the connection pool capacity.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["outcome"] == "confirmed_success"
    assert data["memory_retained"] is True
    assert hindsight.retention_calls == 1

    with get_connection() as connection:
        incident = connection.execute(
            "SELECT * FROM incidents WHERE id = ?",
            (incident_id,),
        ).fetchone()

    assert incident["status"] == "resolved"
    assert incident["root_cause_status"] == "confirmed"
    assert incident["confirmed_root_cause"] == (
        "Database connection pool exhaustion"
    )


# --------------------------------------------------
# REJECTED RECOMMENDATION
# --------------------------------------------------

def test_rejected_recommendation_feedback(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "rejected",
            "reason": "The connection pool was operating normally.",
        },
    )

    assert response.status_code == 200
    assert response.json()["outcome"] == "rejected"
    assert response.json()["memory_retained"] is True

    with get_connection() as connection:
        recommendation = connection.execute(
            "SELECT status FROM recommendations WHERE id = ?",
            (recommendation_id,),
        ).fetchone()

    assert recommendation["status"] == "rejected"


# --------------------------------------------------
# ATTEMPTED BUT FAILED
# --------------------------------------------------

def test_attempted_failed_feedback(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "attempted_failed",
            "reason": "Increasing the pool capacity did not resolve the timeout.",
        },
    )

    assert response.status_code == 200
    assert response.json()["outcome"] == "attempted_failed"
    assert response.json()["memory_retained"] is True

    with get_connection() as connection:
        incident = connection.execute(
            "SELECT status FROM incidents WHERE id = ?",
            (incident_id,),
        ).fetchone()

    assert incident["status"] == "unresolved"


# --------------------------------------------------
# MODIFIED RECOMMENDATION
# --------------------------------------------------

def test_modified_recommendation_feedback(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "modified",
            "modified_recommendation": (
                "Inspect network connectivity between the application and database."
            ),
        },
    )

    assert response.status_code == 200
    assert response.json()["outcome"] == "modified"
    assert response.json()["memory_retained"] is True


# --------------------------------------------------
# NOT INVESTIGATED
# --------------------------------------------------

def test_not_investigated_is_not_retained(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "not_investigated",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["outcome"] == "not_investigated"
    assert data["memory_retained"] is False
    assert hindsight.retention_calls == 0

    with get_connection() as connection:
        feedback = connection.execute(
            """
            SELECT outcome, memory_retention_status
            FROM feedback
            WHERE incident_id = ?
            """,
            (incident_id,),
        ).fetchone()

    assert feedback["outcome"] == "not_investigated"
    assert feedback["memory_retention_status"] == "pending"


# --------------------------------------------------
# HINDSIGHT RETENTION FAILURE
# --------------------------------------------------

def test_feedback_survives_hindsight_failure(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    hindsight.should_fail = True

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "attempted_failed",
            "reason": "The proposed fix did not work.",
        },
    )

    assert response.status_code == 200
    assert response.json()["memory_retained"] is False

    with get_connection() as connection:
        feedback = connection.execute(
            """
            SELECT outcome, memory_retention_status
            FROM feedback
            WHERE incident_id = ?
            """,
            (incident_id,),
        ).fetchone()

    assert feedback is not None
    assert feedback["outcome"] == "attempted_failed"
    assert feedback["memory_retention_status"] == "failed"


# --------------------------------------------------
# INVALID FEEDBACK
# --------------------------------------------------

def test_success_without_root_cause_returns_422(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "confirmed_success",
            "resolution": "Restarted the service.",
        },
    )

    assert response.status_code == 422


def test_rejected_without_reason_returns_422(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "rejected",
        },
    )

    assert response.status_code == 422


# --------------------------------------------------
# UNKNOWN RECOMMENDATION
# --------------------------------------------------



# --------------------------------------------------
# FEEDBACK PRIVACY REGRESSION TESTS
# --------------------------------------------------

def test_feedback_is_sanitized_before_sqlite_and_hindsight(
    client,
    feedback_setup,
):
    service, hindsight, incident_id, recommendation_id = feedback_setup

    class RedactingScanner:
        def sanitize(self, text):
            return SimpleNamespace(
                sanitized_text=text.replace(
                    "PRIVATE_VALUE",
                    "[REDACTED]",
                ),
                redactions_by_type={"test_secret": 1},
                total_redactions=1,
            )

    service.privacy_scanner = RedactingScanner()

    captured = {}

    def capture_feedback(incident, feedback, recommendation):
        captured["feedback"] = feedback
        hindsight.retention_calls += 1
        return True

    hindsight.retain_feedback = capture_feedback

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "confirmed_success",
            "reason": "PRIVATE_VALUE reason",
            "confirmed_root_cause": "PRIVATE_VALUE root cause",
            "resolution": "PRIVATE_VALUE resolution",
            "modified_recommendation": "PRIVATE_VALUE recommendation",
        },
    )

    assert response.status_code == 200

    expected = {
        "reason": "[REDACTED] reason",
        "confirmed_root_cause": "[REDACTED] root cause",
        "resolution": "[REDACTED] resolution",
        "modified_recommendation": "[REDACTED] recommendation",
    }

    with get_connection() as connection:
        saved = connection.execute(
            """
            SELECT reason, confirmed_root_cause, resolution,
                   modified_recommendation
            FROM feedback
            WHERE incident_id = ?
            """,
            (incident_id,),
        ).fetchone()

        incident = connection.execute(
            """
            SELECT confirmed_root_cause, resolution
            FROM incidents
            WHERE id = ?
            """,
            (incident_id,),
        ).fetchone()

    assert dict(saved) == expected
    assert incident["confirmed_root_cause"] == expected["confirmed_root_cause"]
    assert incident["resolution"] == expected["resolution"]

    retained_feedback = captured["feedback"]

    for field, value in expected.items():
        assert getattr(retained_feedback, field) == value

    assert "PRIVATE_VALUE" not in str(dict(saved))
    assert hindsight.retention_calls == 1


def test_feedback_is_not_saved_when_privacy_scanner_fails(
    client,
    feedback_setup,
):
    service, hindsight, incident_id, recommendation_id = feedback_setup

    def failing_scanner(text):
        raise RuntimeError("Simulated privacy scanner failure")

    service.privacy_scanner.sanitize = failing_scanner

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": recommendation_id,
            "outcome": "rejected",
            "reason": "Sensitive feedback that must not be saved.",
        },
    )

    assert response.status_code == 503
    assert "Simulated privacy scanner failure" not in response.text

    with get_connection() as connection:
        saved = connection.execute(
            """
            SELECT id
            FROM feedback
            WHERE incident_id = ?
            """,
            (incident_id,),
        ).fetchall()

    assert saved == []
    assert hindsight.retention_calls == 0

def test_unknown_recommendation_returns_404(
    client,
    feedback_setup,
):

    service, hindsight, incident_id, recommendation_id = feedback_setup

    response = client.post(
        f"/api/v1/incidents/{incident_id}/feedback",
        json={
            "recommendation_id": "unknown-recommendation",
            "outcome": "rejected",
            "reason": "Testing an unknown recommendation.",
        },
    )

    assert response.status_code == 404
