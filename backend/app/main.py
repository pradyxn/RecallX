
from fastapi import FastAPI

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

app = FastAPI(
    title="RecallX API",
    description="AI Incident Response and Learning Platform",
    version="1.0.0",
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
