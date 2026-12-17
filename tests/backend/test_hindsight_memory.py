
from types import SimpleNamespace

import pytest

from backend.app.models.domain import (
    Incident,
    Feedback,
    Recommendation,
    SourceType,
    IncidentStatus,
    FeedbackOutcome,
)
from backend.app.services.hindsight_memory import (
    HindsightMemory,
    HindsightConfigurationError,
    HindsightOperationError,
)


class FakeHindsightClient:
    """Test-only fake. Does not contact real Hindsight."""

    def __init__(self, retain_success=True, memories=None):
        self.retain_success = retain_success
        self.memories = memories or []
        self.retain_calls = []
        self.recall_calls = []

    def retain(self, **kwargs):
        self.retain_calls.append(kwargs)
        return SimpleNamespace(success=self.retain_success)

    def recall(self, **kwargs):
        self.recall_calls.append(kwargs)
        return SimpleNamespace(results=self.memories)


@pytest.fixture
def incident():
    return Incident(
        id="incident-001",
        company_id="technova",
        title="Database connection timeout",
        service_name="order-service",
        environment="production",
        source_type=SourceType.MANUAL,
        sanitized_content="Database connection pool exhausted.",
        created_at="2026-12-17T06:00:00Z",
        status=IncidentStatus.INVESTIGATED,
        category="database",
    )


@pytest.fixture
def successful_feedback():
    return Feedback(
        id="feedback-001",
        incident_id="incident-001",
        recommendation_id="recommendation-001",
        outcome=FeedbackOutcome.CONFIRMED_SUCCESS,
        created_at="2026-12-17T06:05:00Z",
        confirmed_root_cause="Database connection pool exhaustion",
        resolution="Increased the connection pool limit.",
    )


@pytest.fixture
def recommendation():
    return Recommendation(
        id="recommendation-001",
        incident_id="incident-001",
        title="Increase connection pool",
        action="Increase the database connection pool limit.",
        rationale="The connection pool appears exhausted.",
        created_at="2026-12-17T06:02:00Z",
    )


@pytest.fixture
def configured_banks(monkeypatch):
    monkeypatch.setenv("HINDSIGHT_BASE_URL", "https://example.invalid")
    monkeypatch.setenv("HINDSIGHT_API_KEY", "test-key")
    monkeypatch.setenv("HINDSIGHT_TECHNOVA_BANK_ID", "technova-test-bank")
    monkeypatch.setenv("HINDSIGHT_CLOUDWORKS_BANK_ID", "cloudworks-test-bank")


def test_successful_feedback_is_retained(
    incident, successful_feedback, recommendation,
    configured_banks
):
    client = FakeHindsightClient()
    memory = HindsightMemory(client=client)

    result = memory.retain_feedback(
        incident,
        successful_feedback,
        recommendation,
    )

    assert result is True
    assert len(client.retain_calls) == 1

    saved = client.retain_calls[0]

    assert saved["bank_id"] == "technova-test-bank"
    assert saved["document_id"] == "recallx-feedback-001"
    assert saved["retain_async"] is False
    assert "Engineer-confirmed root cause" in saved["content"]
    assert "Verified resolution" in saved["content"]


def test_failed_retention_is_reported(
    incident, successful_feedback, recommendation,
    configured_banks
):
    client = FakeHindsightClient(retain_success=False)
    memory = HindsightMemory(client=client)

    with pytest.raises(HindsightOperationError):
        memory.retain_feedback(
            incident,
            successful_feedback,
            recommendation,
        )


def test_not_investigated_is_not_retained(
    incident, recommendation, configured_banks
):
    client = FakeHindsightClient()
    memory = HindsightMemory(client=client)

    feedback = Feedback(
        id="feedback-002",
        incident_id=incident.id,
        recommendation_id=recommendation.id,
        outcome=FeedbackOutcome.NOT_INVESTIGATED,
        created_at="2026-12-17T06:10:00Z",
    )

    result = memory.retain_feedback(
        incident,
        feedback,
        recommendation,
    )

    assert result is False
    assert client.retain_calls == []


def test_recall_returns_memory_details(configured_banks):
    fake_memory = SimpleNamespace(
        id="memory-001",
        text="A previous database timeout was resolved by increasing the pool.",
        type="world",
        metadata={
            "source_incident_id": "incident-previous"
        },
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall(
        company_id="technova",
        query="database connection timeout",
        limit=5,
    )

    assert len(results) == 1
    assert results[0].id == "memory-001"
    assert results[0].source_incident_id == "incident-previous"
    assert "increasing the pool" in results[0].summary

    assert client.recall_calls[0]["bank_id"] == "technova-test-bank"


def test_each_company_uses_its_own_bank(configured_banks):
    client = FakeHindsightClient()
    memory = HindsightMemory(client=client)

    memory.recall("technova", "database timeout")
    memory.recall("cloudworks", "payment API failure")

    assert client.recall_calls[0]["bank_id"] == "technova-test-bank"
    assert client.recall_calls[1]["bank_id"] == "cloudworks-test-bank"


def test_unknown_company_is_rejected():
    client = FakeHindsightClient()
    memory = HindsightMemory(client=client)

    with pytest.raises(ValueError):
        memory.recall("unknown-company", "database timeout")

    assert client.recall_calls == []


def test_missing_bank_configuration_is_rejected(monkeypatch):
    monkeypatch.setenv("HINDSIGHT_BASE_URL", "https://example.invalid")
    monkeypatch.setenv("HINDSIGHT_API_KEY", "test-key")
    monkeypatch.delenv("HINDSIGHT_TECHNOVA_BANK_ID", raising=False)

    memory = HindsightMemory(client=FakeHindsightClient())

    with pytest.raises(HindsightConfigurationError):
        memory.recall("technova", "database timeout")


def test_recall_rejects_empty_query(configured_banks):
    memory = HindsightMemory(client=FakeHindsightClient())

    with pytest.raises(ValueError):
        memory.recall("technova", "   ")


def test_recall_rejects_invalid_limit(configured_banks):
    memory = HindsightMemory(client=FakeHindsightClient())

    with pytest.raises(ValueError):
        memory.recall("technova", "database timeout", limit=0)
