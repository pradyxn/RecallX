
import pytest

from types import SimpleNamespace

from backend.app.db.database import (
    get_connection,
    initialize_database,
)

from backend.app.schemas.api import CreateIncidentRequest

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
    assert "secret@example.com" not in incident["sanitized_content"]
    assert "[REDACTED_EMAIL]" in incident["sanitized_content"]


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
