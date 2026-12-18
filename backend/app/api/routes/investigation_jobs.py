"""Small in-process background investigation jobs with cooperative cancellation."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import threading
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.api.routes.incidents import get_incident_service
from backend.app.schemas.api import InvestigateIncidentRequest
from backend.app.services.incident_service import (
    IncidentNotFoundError,
    IncidentService,
    InvestigationFailure,
    IncidentPersistenceError,
)

router = APIRouter()
_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="recallx-investigation")
_lock = threading.RLock()
_jobs: dict[str, dict] = {}
_MAX_RETAINED_JOBS = 200
_MAX_ACTIVE_JOBS = 8

STAGE_PROGRESS = {
    "queued": 0,
    "sanitizing": 12,
    "recalling_memory": 34,
    "analysing": 58,
    "ranking_hypotheses": 86,
    "complete": 100,
    "failed": 100,
    "cancelled": 100,
}


class InvestigationCancelled(Exception):
    """Cooperative cancellation marker raised between investigation stages."""


def _public_job(job: dict) -> dict:
    """Return only the documented job fields, never internal service objects."""
    return {
        "job_id": job["job_id"],
        "incident_id": job["incident_id"],
        "status": job["status"],
        "stage": job["stage"],
        "progress": job["progress"],
        "memory_enabled": job["memory_enabled"],
        "result": job.get("result"),
        "error": job.get("error"),
        "created_at": job["created_at"],
        "updated_at": job["updated_at"],
    }


def _update_job(job_id: str, **values) -> None:
    with _lock:
        job = _jobs.get(job_id)
        if not job:
            return
        if "stage" in values:
            values["progress"] = STAGE_PROGRESS.get(values["stage"], job["progress"])
        values["updated_at"] = datetime.now(timezone.utc).isoformat()
        job.update(values)


def _run_job(
    job_id: str,
    incident_id: str,
    request: InvestigateIncidentRequest,
    service: IncidentService,
) -> None:
    _update_job(job_id, status="running", stage="sanitizing")

    def report_stage(stage: str) -> None:
        with _lock:
            job = _jobs[job_id]
            if job.get("cancel_requested"):
                raise InvestigationCancelled()
            job["stage"] = stage
            job["progress"] = STAGE_PROGRESS.get(stage, job["progress"])
            job["updated_at"] = datetime.now(timezone.utc).isoformat()

    try:
        result = service.investigate_incident(
            incident_id=incident_id,
            request=request,
            progress_callback=report_stage,
        )
        with _lock:
            cancelled = bool(_jobs.get(job_id, {}).get("cancel_requested"))
        if cancelled:
            _update_job(
                job_id,
                status="cancelled",
                stage="cancelled",
                result=None,
                error="Investigation cancelled before results were saved.",
            )
            return
        _update_job(
            job_id,
            status="complete",
            stage="complete",
            result=result.model_dump(mode="json"),
            error=None,
        )
    except InvestigationCancelled:
        _update_job(
            job_id,
            status="cancelled",
            stage="cancelled",
            result=None,
            error="Investigation cancelled before results were saved.",
        )
    except (IncidentNotFoundError, InvestigationFailure, IncidentPersistenceError):
        _update_job(
            job_id,
            status="failed",
            stage="failed",
            result=None,
            error="Investigation could not be completed. Check service status and retry.",
        )
    except Exception:
        _update_job(
            job_id,
            status="failed",
            stage="failed",
            result=None,
            error="An unexpected investigation error occurred. Retry the investigation.",
        )


def _prune_completed_jobs() -> None:
    """Bound in-memory polling history without evicting active work."""
    with _lock:
        terminal = sorted(
            (
                (job_id, job)
                for job_id, job in _jobs.items()
                if job.get("status") in {"complete", "failed", "cancelled"}
            ),
            key=lambda pair: pair[1].get("updated_at", ""),
        )
        excess = max(0, len(_jobs) - _MAX_RETAINED_JOBS + 1)
        for job_id, _job in terminal[:excess]:
            _jobs.pop(job_id, None)


@router.post(
    "/incidents/{incident_id}/investigate/jobs",
    status_code=status.HTTP_202_ACCEPTED,
)
def start_investigation_job(
    incident_id: str,
    request: InvestigateIncidentRequest,
    service: IncidentService = Depends(get_incident_service),
):
    """Queue a background investigation and return its polling identifier."""
    try:
        service._load_incident(incident_id)
    except IncidentNotFoundError:
        raise HTTPException(status_code=404, detail="Incident not found.") from None

    _prune_completed_jobs()
    job_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    job = {
        "job_id": job_id,
        "incident_id": incident_id,
        "status": "queued",
        "stage": "queued",
        "progress": 0,
        "memory_enabled": bool(request.memory_enabled),
        "result": None,
        "error": None,
        "cancel_requested": False,
        "created_at": now,
        "updated_at": now,
    }
    with _lock:
        active_count = sum(
            1 for existing in _jobs.values()
            if existing.get("status") in {"queued", "running", "cancel_requested"}
        )
        if active_count >= _MAX_ACTIVE_JOBS:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "RecallX is handling the maximum number of concurrent "
                    "investigations. Retry shortly."
                ),
            )
        _jobs[job_id] = job
    _executor.submit(_run_job, job_id, incident_id, request, service)
    return _public_job(job)


@router.get("/investigations/{job_id}")
def get_investigation_job(job_id: str):
    """Return one job's current stage or completed investigation result."""
    with _lock:
        job = _jobs.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Investigation job not found.")
        return _public_job(job)


@router.post("/investigations/{job_id}/cancel")
def cancel_investigation_job(job_id: str):
    """Request cooperative cancellation between provider and persistence stages."""
    with _lock:
        job = _jobs.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Investigation job not found.")
        if job["status"] in {"complete", "failed", "cancelled"}:
            return _public_job(job)
        # Once ranking/persistence has started, cancellation is no longer safe.
        if job.get("stage") == "ranking_hypotheses":
            return _public_job(job)
        job["cancel_requested"] = True
        job["status"] = "cancel_requested"
        job["updated_at"] = datetime.now(timezone.utc).isoformat()
        return _public_job(job)
