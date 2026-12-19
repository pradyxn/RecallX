
from types import SimpleNamespace

import math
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
    assert "service:order-service" in saved["tags"]
    assert "category:database" in saved["tags"]
    assert "environment:production" in saved["tags"]
    assert "outcome:confirmed_success" in saved["tags"]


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
            "source_incident_id": "incident-previous",
            "service_name": "order-service",
            "category": "database",
            "environment": "production",
            "outcome": "confirmed_success",
        },
        tags=["service:order-service", "category:database"],
        scores=SimpleNamespace(
            final=0.91,
            semantic=0.88,
            keyword=0.72,
            reranker=0.95,
        ),
        proof_count=3,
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
    assert results[0].tags == (
        "service:order-service",
        "category:database",
    )
    assert results[0].service_name == "order-service"
    assert results[0].category == "database"
    assert results[0].environment == "production"
    assert results[0].outcome == "confirmed_success"
    assert results[0].scores == {
        "final": 0.91,
        "semantic": 0.88,
        "keyword": 0.72,
        "reranker": 0.95,
    }
    assert results[0].proof_count == 3

    assert client.recall_calls[0]["bank_id"] == "technova-test-bank"
    assert client.recall_calls[0]["rerank"] == {
        "prune": True,
        "dedup": True,
    }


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


def test_recall_ignores_malformed_optional_metadata(configured_banks):
    fake_memory = SimpleNamespace(
        id="memory-malformed",
        text="Previous payment API incident.",
        type="experience",
        metadata={
            "source_incident_id": "incident-previous",
            "service_name": 123,
            "category": None,
            "environment": {"unexpected": "object"},
        },
        tags=["service:payment-api", 123],
        scores=SimpleNamespace(
            final="not-a-number",
            semantic=0.8,
            keyword=None,
            reranker=False,
        ),
        proof_count=True,
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall(
        company_id="technova",
        query="payment API incident",
    )

    assert len(results) == 1
    assert results[0].service_name is None
    assert results[0].category is None
    assert results[0].environment is None
    assert results[0].tags == ("service:payment-api",)
    assert results[0].scores == {
        "final": None,
        "semantic": 0.8,
        "keyword": None,
        "reranker": None,
    }
    assert results[0].proof_count is None


@pytest.mark.parametrize(
    "source_incident_id",
    [None, 123, {"unexpected": "object"}, "", "   "],
)
def test_recall_ignores_invalid_source_incident_id(
    configured_banks,
    source_incident_id,
):
    fake_memory = SimpleNamespace(
        id="memory-invalid-source",
        text="Previous incident memory.",
        type="world",
        metadata={"source_incident_id": source_incident_id},
        tags=[],
        scores=None,
        proof_count=None,
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall("technova", "previous incident")

    assert len(results) == 1
    assert results[0].source_incident_id is None


def test_recall_preserves_valid_source_incident_id(configured_banks):
    fake_memory = SimpleNamespace(
        id="memory-valid-source",
        text="Previous incident memory.",
        type="world",
        metadata={"source_incident_id": "incident-previous"},
        tags=[],
        scores=None,
        proof_count=None,
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall("technova", "previous incident")

    assert results[0].source_incident_id == "incident-previous"


def test_recall_rejects_non_finite_scores(configured_banks):
    fake_memory = SimpleNamespace(
        id="memory-non-finite",
        text="Memory with malformed scores.",
        type="world",
        metadata={"source_incident_id": "incident-previous"},
        tags=[],
        scores=SimpleNamespace(
            final=float("nan"),
            semantic=float("inf"),
            keyword=float("-inf"),
            reranker=0.75,
        ),
        proof_count=1,
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall("technova", "database incident")

    assert len(results) == 1
    assert results[0].scores == {
        "final": None,
        "semantic": None,
        "keyword": None,
        "reranker": 0.75,
    }

    assert all(
        value is None or math.isfinite(value)
        for value in results[0].scores.values()
    )


def test_recall_preserves_finite_scores(configured_banks):
    fake_memory = SimpleNamespace(
        id="memory-finite",
        text="Memory with valid scores.",
        type="world",
        metadata={},
        tags=[],
        scores=SimpleNamespace(
            final=0.91,
            semantic=0.82,
            keyword=0.73,
            reranker=0.64,
        ),
        proof_count=2,
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall("technova", "database incident")

    assert results[0].scores == {
        "final": 0.91,
        "semantic": 0.82,
        "keyword": 0.73,
        "reranker": 0.64,
    }


def test_recall_rejects_foreign_company_memory(configured_banks):
    fake_memory = SimpleNamespace(
        id="foreign-memory",
        text="CloudWorks payment gateway incident.",
        type="world",
        metadata={
            "company_id": "cloudworks",
            "source_incident_id": "cloudworks-incident-001",
        },
        tags=[],
        scores=None,
        proof_count=None,
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall("technova", "payment gateway incident")

    assert results == []


def test_recall_accepts_matching_company_memory(configured_banks):
    fake_memory = SimpleNamespace(
        id="valid-memory",
        text="TechNova database incident.",
        type="world",
        metadata={
            "company_id": "technova",
            "source_incident_id": "technova-incident-001",
        },
        tags=[],
        scores=None,
        proof_count=None,
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall("technova", "database incident")

    assert len(results) == 1
    assert results[0].id == "valid-memory"


def test_recall_rejects_invalid_company_metadata(configured_banks):
    fake_memory = SimpleNamespace(
        id="invalid-company-memory",
        text="Memory with invalid company attribution.",
        type="world",
        metadata={
            "company_id": "unknown-company",
            "source_incident_id": "incident-001",
        },
        tags=[],
        scores=None,
        proof_count=None,
    )

    client = FakeHindsightClient(memories=[fake_memory])
    memory = HindsightMemory(client=client)

    results = memory.recall("technova", "database incident")

    assert results == []
