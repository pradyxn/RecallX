"""FastAPI application, safe observability, and readiness endpoints."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import json
import logging
import os
import secrets
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from backend.app.core.config import get_settings
from backend.app.db.database import get_connection, initialize_database
from backend.app.api.routes.companies import router as companies_router
from backend.app.api.routes.incidents import router as incidents_router
from backend.app.api.routes.memories import router as memories_router
from backend.app.api.routes.investigation_jobs import router as investigation_jobs_router

logger = logging.getLogger("recallx.api")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Validate critical configuration and initialize SQLite safely."""
    try:
        settings = get_settings()
    except (ValueError, OSError) as exc:
        raise RuntimeError(
            f"RecallX startup configuration error: {exc}"
        ) from exc

    if settings.api_mode == "live" and not settings.groq_api_key:
        raise RuntimeError(
            "RecallX startup failed: GROQ_API_KEY is missing. "
            "Add it to the backend .env file or set RECALLX_API_MODE=mock."
        )
    hindsight_ready = all((
        settings.hindsight_base_url,
        settings.hindsight_api_key,
        settings.hindsight_technova_bank_id,
        settings.hindsight_cloudworks_bank_id,
    ))
    if settings.api_mode == "live" and not hindsight_ready:
        logger.warning(json.dumps({
            "event": "hindsight_not_configured",
            "fallback": "investigations_continue_without_memory",
        }))
    try:
        initialize_database()
    except Exception as exc:
        raise RuntimeError(
            f"RecallX startup failed while initializing SQLite: {exc}"
        ) from exc
    yield


app = FastAPI(
    title="RecallX API",
    description="AI Incident Response and Learning Platform",
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_observability(request: Request, call_next):
    """Attach a request ID and log metadata without request bodies or secrets."""
    supplied_id = request.headers.get("X-Request-ID", "")
    request_id = supplied_id if (
        supplied_id and len(supplied_id) <= 80
        and all(ch.isalnum() or ch in "-_." for ch in supplied_id)
    ) else str(uuid.uuid4())
    request.state.request_id = request_id
    started = time.perf_counter()

    shared_token = os.getenv("RECALLX_SHARED_ACCESS_TOKEN", "").strip()
    if shared_token and request.url.path.startswith("/api/"):
        supplied_token = request.headers.get("X-RecallX-Token", "")
        if not secrets.compare_digest(supplied_token, shared_token):
            response = create_error_response(
                401,
                "A valid RecallX access token is required.",
            )
            response.headers["X-Request-ID"] = request_id
            return response
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        logger.info(json.dumps({
            "event": "http_request",
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": status_code,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }, separators=(",", ":")))


def get_error_code(status_code: int, detail: str = "") -> str:
    """Return a stable error code for the public API."""
    detail_lower = detail.lower()
    if status_code == 400:
        return "INVALID_REQUEST"
    if status_code == 404:
        return "NOT_FOUND"
    if status_code == 413:
        return "CONTENT_TOO_LARGE"
    if status_code == 422:
        return "VALIDATION_ERROR"
    if status_code == 429:
        return "RATE_LIMITED"
    if status_code == 500:
        return "INTERNAL_ERROR"
    if status_code == 502:
        return "UPSTREAM_LLM_ERROR"
    if status_code == 503:
        if "privacy" in detail_lower:
            return "PRIVACY_SCAN_FAILED"
        if "hindsight" in detail_lower or "memory" in detail_lower:
            return "HINDSIGHT_UNAVAILABLE"
        return "SERVICE_UNAVAILABLE"
    return "HTTP_ERROR"


def create_error_response(status_code: int, message: str, details: dict | None = None):
    """Create the existing standardized RecallX error envelope."""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": get_error_code(status_code, message),
                "message": message,
                "details": details or {},
            }
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Convert HTTP exceptions into the public error envelope."""
    message = exc.detail if isinstance(exc.detail, str) else "The request could not be completed."
    return create_error_response(exc.status_code, message)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return safe validation errors without echoing user-supplied values."""
    field_errors = []
    for error in exc.errors():
        location = error.get("loc", ())
        field_name = ".".join(str(part) for part in location if part != "body")
        field_errors.append({
            "field": field_name or "request",
            "message": error.get("msg", "Invalid request value."),
        })
    return create_error_response(
        422,
        "Request validation failed.",
        {"fields": field_errors},
    )


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    """Hide implementation detail from callers."""
    logger.exception(
        "Unhandled API exception",
        extra={"request_id": getattr(request.state, "request_id", None)},
    )
    return create_error_response(
        500,
        "An unexpected internal server error occurred.",
    )


@app.get("/healthz")
def health_check():
    """Report database and provider configuration without revealing credentials."""
    settings = get_settings()
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1").fetchone()
        database_state = "ok"
    except Exception:
        database_state = "unavailable"

    groq_state = "configured" if settings.groq_api_key else "missing"
    hindsight_ready = all((
        settings.hindsight_base_url,
        settings.hindsight_api_key,
        settings.hindsight_technova_bank_id,
        settings.hindsight_cloudworks_bank_id,
    ))
    hindsight_state = "configured" if hindsight_ready else "missing"
    return {
        "status": "ok" if database_state == "ok" else "degraded",
        "version": "1.0.0",
        "mode": settings.api_mode,
        "db": {"status": database_state},
        "groq": {"status": groq_state},
        "hindsight": {"status": hindsight_state},
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


app.include_router(companies_router, prefix="/api/v1")
app.include_router(incidents_router, prefix="/api/v1")
app.include_router(memories_router, prefix="/api/v1")
app.include_router(investigation_jobs_router, prefix="/api/v1")
