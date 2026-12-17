
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api.routes import memories


@pytest.fixture
def client():
    return TestClient(app)


class FakeHindsightMemory:
    """Fake memory service for API route testing."""

    def __init__(self, *args, **kwargs):
        pass

    def recall(self, company_id, query, limit=5):
        return [
            SimpleNamespace(
                id="memory-001",
                source_incident_id="incident-001",
                summary="Previous database connection timeout.",
            ),
            SimpleNamespace(
                id="memory-002",
                source_incident_id="incident-002",
                summary="Database connection pool exhaustion.",
            ),
        ]


def test_memory_search_returns_200(client, monkeypatch):
    monkeypatch.setattr(
        memories,
        "HindsightMemory",
        FakeHindsightMemory,
    )

    response = client.get(
        "/api/v1/memories/search",
        params={
            "company_id": "technova",
            "q": "database timeout",
        },
    )

    assert response.status_code == 200


def test_memory_search_returns_recalled_memories(client, monkeypatch):
    monkeypatch.setattr(
        memories,
        "HindsightMemory",
        FakeHindsightMemory,
    )

    response = client.get(
        "/api/v1/memories/search",
        params={
            "company_id": "technova",
            "q": "database timeout",
        },
    )

    data = response.json()

    assert len(data["items"]) == 2

    assert data["items"][0]["id"] == "memory-001"
    assert data["items"][0]["source_incident_id"] == "incident-001"


def test_memory_search_does_not_invent_missing_source_ids(
    client,
    monkeypatch,
):
    class MissingSourceMemory:
        def __init__(self, *args, **kwargs):
            pass

        def recall(self, company_id, query, limit=5):
            return [
                SimpleNamespace(
                    id="memory-003",
                    source_incident_id=None,
                    summary="Memory without source incident.",
                )
            ]

    monkeypatch.setattr(
        memories,
        "HindsightMemory",
        MissingSourceMemory,
    )

    response = client.get(
        "/api/v1/memories/search",
        params={
            "company_id": "technova",
            "q": "database",
        },
    )

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_memory_search_rejects_unknown_company(client):
    response = client.get(
        "/api/v1/memories/search",
        params={
            "company_id": "unknown",
            "q": "database",
        },
    )

    assert response.status_code == 422


def test_memory_search_rejects_empty_query(client):
    response = client.get(
        "/api/v1/memories/search",
        params={
            "company_id": "technova",
            "q": "",
        },
    )

    assert response.status_code == 422


def test_memory_search_rejects_invalid_limit(client):
    response = client.get(
        "/api/v1/memories/search",
        params={
            "company_id": "technova",
            "q": "database",
            "limit": 0,
        },
    )

    assert response.status_code == 422


def test_memory_search_rejects_arbitrary_bank_id(client, monkeypatch):
    # The route must derive the bank from the validated company ID, not from
    # an untrusted bank_id query parameter. Stub Hindsight so this contract
    # test never depends on local credentials or a live Hindsight service.
    monkeypatch.setattr(
        memories,
        "HindsightMemory",
        FakeHindsightMemory,
    )

    response = client.get(
        "/api/v1/memories/search",
        params={
            "company_id": "technova",
            "q": "database",
            "bank_id": "some-other-company-bank",
        },
    )

    assert response.status_code == 200
    assert "bank_id" not in response.json()
    assert response.json()["items"][0]["source_incident_id"] == "incident-001"
