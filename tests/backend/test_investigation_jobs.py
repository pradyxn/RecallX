"""Regression coverage for background investigation progress and cancellation."""

from __future__ import annotations

from threading import Event
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.routes.incidents import get_incident_service
from backend.app.api.routes.investigation_jobs import router


class FakeInvestigationResult:
    def model_dump(self, mode="json"):
        return {
            "incident_id": "incident-1",
            "memory_enabled": True,
            "analysis": {
                "root_cause_status": "unconfirmed",
                "possible_causes": [],
                "investigation_steps": [],
            },
            "recalled_memories": [],
            "recommendations": [],
            "warnings": [],
        }


class FakeService:
    def _load_incident(self, incident_id):
        assert incident_id == "incident-1"

    def investigate_incident(self, incident_id, request, progress_callback=None):
        for stage in ("sanitizing", "recalling_memory", "analysing", "ranking_hypotheses"):
            if progress_callback:
                progress_callback(stage)
        return FakeInvestigationResult()


def _test_client(service):
    application = FastAPI()
    application.include_router(router, prefix="/api/v1")
    application.dependency_overrides[get_incident_service] = lambda: service
    return TestClient(application)


def _poll_until(client, job_id, expected_status, attempts=80):
    latest = None
    for _ in range(attempts):
        latest = client.get(f"/api/v1/investigations/{job_id}").json()
        if latest["status"] == expected_status:
            return latest
        time.sleep(0.01)
    raise AssertionError(
        f"Job did not reach {expected_status!r}; last response was {latest!r}"
    )


def test_investigation_job_reports_stages_and_final_result():
    client = _test_client(FakeService())
    response = client.post(
        "/api/v1/incidents/incident-1/investigate/jobs",
        json={"memory_enabled": True},
    )
    assert response.status_code == 202
    started = response.json()
    assert started["job_id"]
    assert started["incident_id"] == "incident-1"
    assert started["status"] in {"queued", "running", "complete"}

    completed = _poll_until(client, started["job_id"], "complete")
    assert completed["stage"] == "complete"
    assert completed["progress"] == 100
    assert completed["result"]["analysis"]["root_cause_status"] == "unconfirmed"


def test_investigation_job_can_be_cancelled_before_persistence():
    started_provider = Event()
    allow_provider_to_return = Event()

    class BlockingService(FakeService):
        def investigate_incident(self, incident_id, request, progress_callback=None):
            if progress_callback:
                progress_callback("sanitizing")
                progress_callback("recalling_memory")
                progress_callback("analysing")
            started_provider.set()
            assert allow_provider_to_return.wait(timeout=3)
            # The job callback observes cancellation before result persistence.
            if progress_callback:
                progress_callback("ranking_hypotheses")
            return FakeInvestigationResult()

    client = _test_client(BlockingService())
    response = client.post(
        "/api/v1/incidents/incident-1/investigate/jobs",
        json={"memory_enabled": True},
    )
    job_id = response.json()["job_id"]
    assert started_provider.wait(timeout=3)

    cancellation = client.post(f"/api/v1/investigations/{job_id}/cancel")
    assert cancellation.status_code == 200
    assert cancellation.json()["status"] == "cancel_requested"
    allow_provider_to_return.set()

    cancelled = _poll_until(client, job_id, "cancelled")
    assert cancelled["result"] is None
    assert cancelled["stage"] == "cancelled"
