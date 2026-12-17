
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from backend.app.db.database import initialize_database

from backend.app.api.routes.companies import (
    router as companies_router,
)

from backend.app.api.routes.incidents import (
    router as incidents_router,
)

from backend.app.api.routes.memories import (
    router as memories_router,
)


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize the local schema without deleting existing application data."""
    initialize_database()
    yield


app = FastAPI(
    title="RecallX API",
    description="AI Incident Response and Learning Platform",
    version="1.0.0",
    lifespan=lifespan,
)


# --------------------------------------------------
# STANDARDIZED ERROR CODES
# --------------------------------------------------

def get_error_code(status_code: int, detail: str = "") -> str:
    """Return a consistent error code for API responses."""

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


def create_error_response(
    status_code: int,
    message: str,
    details: dict | None = None,
):
    """Create the standard RecallX error response."""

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


# --------------------------------------------------
# HTTP EXCEPTION HANDLER
# --------------------------------------------------

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
):
    """Convert HTTP exceptions into the RecallX error format."""

    if isinstance(exc.detail, str):
        message = exc.detail
    else:
        message = "The request could not be completed."

    return create_error_response(
        status_code=exc.status_code,
        message=message,
    )


# --------------------------------------------------
# REQUEST VALIDATION ERROR HANDLER
# --------------------------------------------------

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    """Return safe validation errors without exposing submitted values."""

    field_errors = []

    for error in exc.errors():
        location = error.get("loc", ())

        field_name = ".".join(
            str(part) for part in location
            if part != "body"
        )

        field_errors.append({
            "field": field_name or "request",
            "message": error.get(
                "msg",
                "Invalid request value.",
            ),
        })

    return create_error_response(
        status_code=422,
        message="Request validation failed.",
        details={
            "fields": field_errors,
        },
    )


# --------------------------------------------------
# UNEXPECTED SERVER ERROR HANDLER
# --------------------------------------------------

@app.exception_handler(Exception)
async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
):
    """Hide internal exceptions and return a safe error response."""

    return create_error_response(
        status_code=500,
        message="An unexpected internal server error occurred.",
    )


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/healthz")
def health_check():
    return {
        "status": "ok",
        "version": "1.0.0",
    }


# --------------------------------------------------
# API ROUTERS
# --------------------------------------------------

app.include_router(
    companies_router,
    prefix="/api/v1",
)

app.include_router(
    incidents_router,
    prefix="/api/v1",
)

app.include_router(
    memories_router,
    prefix="/api/v1",
)
