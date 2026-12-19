
import pytest

from types import SimpleNamespace

from backend.app.db.database import (
    get_connection,
    initialize_database,
)

from backend.app.schemas.api import (
    CreateIncidentRequest,
    InvestigateIncidentRequest,
    SubmitFeedbackRequest,
    AnalysisResponse,
)

from backend.app.services.incident_service import (
    IncidentService,
    PrivacyScanFailure,
)


# --------------------------------------------------
# TEST-ONLY PRIVACY SCANNER
# --------------------------------------------------

class FakePrivacyScanner:

    def sanitize(self, text: str):
        sanitized = text.replace(
            "secret@example.com",
            "[REDACTED_EMAIL]",
        )

        return SimpleNamespace(
            sanitized_text=sanitized,
            redactions_by_type={"email": 1},
            total_redactions=1,
        )


class FailingPrivacyScanner:

    def sanitize(self, text: str):
        raise RuntimeError("Simulated scanner failure")


# --------------------------------------------------
# FAKE GROQ ENGINE
# --------------------------------------------------

class FakeGroqEngine:

    def __init__(self):
        self.received_memories = None

    def analyze_investigation(
        self,
        sanitized_content,
        title,
        service_name,
        environment,
        recalled_memories,
    ):

        self.received_memories = recalled_memories

        analysis = AnalysisResponse(
            category="database",
            severity="high",
            possible_causes=[],
            investigation_steps=[
                "Check database connectivity."
            ],
            root_cause_status="unconfirmed",
        )

        recommendation = SimpleNamespace(
            title="Check connection pool",
            action="Inspect database connection pool settings.",
            rationale=(
                "Connection pool exhaustion may cause timeouts."
            ),
            source_memory_ids=[
                memory["id"]
                for memory in recalled_memories
            ],
        )

        return SimpleNamespace(
            analysis=analysis,
            recommendations=[recommendation],
        )


# --------------------------------------------------
# FAKE HINDSIGHT MEMORY
# --------------------------------------------------

class FakeHindsightMemory:

    def __init__(
        self,
        memories=None,
        retention_result=True,
    ):

        self.memories = memories or []
        self.retention_result = retention_result

        self.recall_calls = []
        self.retention_calls = []

    def recall(
        self,
        company_id,
        query,
        limit=5,
    ):

        self.recall_calls.append({
            "company_id": company_id,
            "query": query,
            "limit": limit,
        })

        return self.memories

    def retain_feedback(
        self,
        incident,
        feedback,
        recommendation,
    ):

        self.retention_calls.append(feedback)

        return self.retention_result


# --------------------------------------------------
# TEST DATABASE
# --------------------------------------------------

@pytest.fixture
def test_database(tmp_path, monkeypatch):

    database_path = tmp_path / "test_recallx.db"

    monkeypatch.setenv(
        "DATABASE_PATH",
        str(database_path),
    )

    initialize_database()

    return database_path


# --------------------------------------------------
# HELPER: CREATE TEST INCIDENT
# --------------------------------------------------

def create_test_incident(service):

    request = CreateIncidentRequest(
        company_id="technova",
        title="Database timeout",
        service_name="Order Service",
        environment="production",
        source_type="manual",
        content="Database connection timed out.",
    )

    return service.create_incident(request)


# --------------------------------------------------
# INCIDENT SUBMISSION TESTS
# --------------------------------------------------

def test_incident_is_saved_with_sanitized_content(test_database):

    request = CreateIncidentRequest(
        company_id="technova",
        title="Database timeout",
        service_name="Order Service",
        environment="production",
        source_type="manual",
        content="Contact secret@example.com for details.",
    )

    service = IncidentService(
        privacy_scanner=FakePrivacyScanner()
    )

    response = service.create_incident(request)

    assert response.company_id == "technova"
    assert response.status == "submitted"

    assert "[REDACTED_EMAIL]" in response.sanitized_preview
    assert "secret@example.com" not in response.sanitized_preview

    with get_connection() as connection:

        incident = connection.execute(
            """
            SELECT sanitized_content
            FROM incidents
            WHERE id = ?
            """,
            (response.id,),
        ).fetchone()

    assert incident is not None

    assert (
        "secret@example.com"
        not in incident["sanitized_content"]
    )

    assert (
        "[REDACTED_EMAIL]"
        in incident["sanitized_content"]
    )


def test_privacy_failure_prevents_incident_storage(test_database):

    request = CreateIncidentRequest(
        company_id="technova",
        title="Sensitive incident",
        service_name="Order Service",
        environment="production",
        source_type="manual",
        content="secret@example.com",
    )

    service = IncidentService(
        privacy_scanner=FailingPrivacyScanner()
    )

    with pytest.raises(PrivacyScanFailure):
        service.create_incident(request)

    with get_connection() as connection:

        count = connection.execute(
            """
            SELECT COUNT(*) AS total
            FROM incidents
            """
        ).fetchone()["total"]

    assert count == 0


def test_incident_is_saved_under_correct_company(test_database):

    request = CreateIncidentRequest(
        company_id="cloudworks",
        title="Payment API error",
        service_name="Payment API",
        environment="production",
        source_type="manual",
        content="Payment API returned HTTP 502.",
    )

    service = IncidentService(
        privacy_scanner=FakePrivacyScanner()
    )

    response = service.create_incident(request)

    assert response.company_id == "cloudworks"

    with get_connection() as connection:

        incident = connection.execute(
            """
            SELECT company_id
            FROM incidents
            WHERE id = ?
            """,
            (response.id,),
        ).fetchone()

    assert incident["company_id"] == "cloudworks"


# --------------------------------------------------
# INVESTIGATION TESTS
# --------------------------------------------------

def test_memory_off_skips_hindsight_recall(test_database):

    hindsight = FakeHindsightMemory()
    groq = FakeGroqEngine()

    service = IncidentService(
        privacy_scanner=FakePrivacyScanner(),
        groq_engine=groq,
        hindsight_memory=hindsight,
    )

    incident = create_test_incident(service)

    response = service.investigate_incident(
        incident.id,
        InvestigateIncidentRequest(
            memory_enabled=False
        ),
    )

    assert response.memory_enabled is False
    assert response.recalled_memories == []

    # Hindsight must not be called when memory is OFF.
    assert hindsight.recall_calls == []

    # Groq must still investigate the incident.
    assert groq.received_memories == []

    with get_connection() as connection:

        saved = connection.execute(
            """
            SELECT memory_enabled
            FROM incidents
            WHERE id = ?
            """,
            (incident.id,),
        ).fetchone()

    assert saved["memory_enabled"] == 0


def test_memory_on_recalls_company_memories(test_database):

    memory = SimpleNamespace(
        id="memory-123",
        summary=(
            "Previous database timeout caused by pool exhaustion."
        ),
        memory_type="experience",
        source_incident_id="previous-incident-123",
    )

    hindsight = FakeHindsightMemory(
        memories=[memory]
    )

    groq = FakeGroqEngine()

    service = IncidentService(
        privacy_scanner=FakePrivacyScanner(),
        groq_engine=groq,
        hindsight_memory=hindsight,
    )

    incident = create_test_incident(service)

    response = service.investigate_incident(
        incident.id,
        InvestigateIncidentRequest(
            memory_enabled=True
        ),
    )

    assert response.memory_enabled is True

    assert len(hindsight.recall_calls) == 1

    assert (
        hindsight.recall_calls[0]["company_id"]
        == "technova"
    )

    recall_query = hindsight.recall_calls[0]["query"]
    assert "Database timeout" in recall_query
    assert "Service: Order Service." in recall_query
    assert "Environment: production." in recall_query

    assert len(response.recalled_memories) == 1

    assert (
        response.recalled_memories[0].id
        == "memory-123"
    )

    # Verify that recalled memory reached Groq.
    assert groq.received_memories[0]["id"] == "memory-123"

    # Verify that the recommendation cites its source memory.
    assert len(response.recommendations) == 1

    assert (
        response.recommendations[0].source_memory_ids
        == ["memory-123"]
    )


# --------------------------------------------------
# FEEDBACK TESTS
# --------------------------------------------------

def test_feedback_is_saved_and_retained(test_database):

    hindsight = FakeHindsightMemory(
        retention_result=True
    )

    groq = FakeGroqEngine()

    service = IncidentService(
        privacy_scanner=FakePrivacyScanner(),
        groq_engine=groq,
        hindsight_memory=hindsight,
    )

    incident = create_test_incident(service)

    investigation = service.investigate_incident(
        incident.id,
        InvestigateIncidentRequest(
            memory_enabled=False
        ),
    )

    recommendation_id = (
        investigation.recommendations[0].id
    )

    response = service.submit_feedback(
        incident.id,
        SubmitFeedbackRequest(
            recommendation_id=recommendation_id,
            outcome="confirmed_success",
            confirmed_root_cause=(
                "Database connection pool exhaustion"
            ),
            resolution=(
                "Increased the connection pool size."
            ),
        ),
    )

    assert response.outcome == "confirmed_success"
    assert response.memory_retained is True

    assert len(hindsight.retention_calls) == 1

    with get_connection() as connection:

        feedback = connection.execute(
            """
            SELECT *
            FROM feedback
            WHERE incident_id = ?
            """,
            (incident.id,),
        ).fetchone()

        saved_incident = connection.execute(
            """
            SELECT
                status,
                root_cause_status,
                confirmed_root_cause
            FROM incidents
            WHERE id = ?
            """,
            (incident.id,),
        ).fetchone()

    assert feedback is not None

    assert (
        feedback["memory_retention_status"]
        == "retained"
    )

    assert saved_incident["status"] == "resolved"

    assert (
        saved_incident["root_cause_status"]
        == "confirmed"
    )

    assert (
        saved_incident["confirmed_root_cause"]
        == "Database connection pool exhaustion"
    )


def test_feedback_survives_hindsight_retention_failure(
    test_database,
):

    hindsight = FakeHindsightMemory(
        retention_result=False
    )

    groq = FakeGroqEngine()

    service = IncidentService(
        privacy_scanner=FakePrivacyScanner(),
        groq_engine=groq,
        hindsight_memory=hindsight,
    )

    incident = create_test_incident(service)

    investigation = service.investigate_incident(
        incident.id,
        InvestigateIncidentRequest(
            memory_enabled=False
        ),
    )

    recommendation_id = (
        investigation.recommendations[0].id
    )

    response = service.submit_feedback(
        incident.id,
        SubmitFeedbackRequest(
            recommendation_id=recommendation_id,
            outcome="attempted_failed",
            reason=(
                "Increasing the connection pool "
                "did not fix the timeout."
            ),
        ),
    )

    assert response.memory_retained is False

    with get_connection() as connection:

        feedback = connection.execute(
            """
            SELECT *
            FROM feedback
            WHERE incident_id = ?
            """,
            (incident.id,),
        ).fetchone()

        saved_incident = connection.execute(
            """
            SELECT status
            FROM incidents
            WHERE id = ?
            """,
            (incident.id,),
        ).fetchone()

    # Feedback must survive even when memory retention fails.
    assert feedback is not None

    assert feedback["outcome"] == "attempted_failed"

    assert (
        feedback["memory_retention_status"]
        == "failed"
    )

    assert saved_incident["status"] == "unresolved"
