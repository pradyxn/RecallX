"""Single API adapter for mock and real RecallX modes."""

from __future__ import annotations

import os
from typing import Any

import httpx


class APIError(RuntimeError):
    def __init__(self, message: str, status_code: int = 500, code: str = "INTERNAL_ERROR", details: dict | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.details = details or {}


class HTTPAPIClient:
    mode = "real"

    def __init__(self, base_url: str | None = None, timeout: float = 15.0):
        self.base_url = (base_url or os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, *, json: dict | None = None, params: dict | None = None) -> dict:
        try:
            with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
                response = client.request(method, path, json=json, params=params)
        except httpx.TimeoutException as exc:
            raise APIError("The backend request timed out. Retry after checking the service.", 503, "BACKEND_TIMEOUT") from exc
        except httpx.HTTPError as exc:
            raise APIError("The backend is unavailable. Check that FastAPI is running and the URL is correct.", 503, "BACKEND_UNAVAILABLE") from exc
        try:
            data = response.json() if response.content else {}
        except ValueError as exc:
            raise APIError("The backend returned an invalid response.", response.status_code, "INVALID_UPSTREAM_RESPONSE") from exc
        if response.is_error:
            error = data.get("error", {}) if isinstance(data, dict) else {}
            raise APIError(
                error.get("message", "The backend request failed."),
                response.status_code,
                error.get("code", "API_REQUEST_FAILED"),
                error.get("details", {}),
            )
        if not isinstance(data, dict):
            raise APIError("The backend response did not match the JSON object contract.", response.status_code, "INVALID_UPSTREAM_RESPONSE")
        return data

    def health(self) -> dict:
        return self._request("GET", "/healthz")

    def get_companies(self) -> dict:
        return self._request("GET", "/api/v1/companies")

    def create_incident(self, payload: dict) -> dict:
        """Normalize the backend's flat response to the mock API envelope.

        FastAPI's CreateIncidentResponse returns incident fields at the top
        level, while MockAPI returns {"incident": {...}}. Pages use the
        mock envelope, so normalize here without changing the backend.
        """
        data = self._request("POST", "/api/v1/incidents", json=payload)
        if isinstance(data.get("incident"), dict):
            return data
        if isinstance(data.get("id"), str) and data["id"]:
            return {"incident": data}
        raise APIError(
            "The backend incident response did not include an incident record.",
            502,
            "INVALID_UPSTREAM_RESPONSE",
        )

    def investigate(self, incident_id: str, payload: dict) -> dict:
        return self._request("POST", f"/api/v1/incidents/{incident_id}/investigate", json=payload)

    def submit_feedback(self, incident_id: str, payload: dict) -> dict:
        return self._request("POST", f"/api/v1/incidents/{incident_id}/feedback", json=payload)

    def get_incident(self, incident_id: str) -> dict:
        return self._request("GET", f"/api/v1/incidents/{incident_id}")

    def list_incidents(self, company_id: str, limit: int = 50) -> dict:
        return self._request("GET", f"/api/v1/companies/{company_id}/incidents", params={"limit": limit})

    def search_memories(self, company_id: str, q: str, limit: int = 5) -> dict:
        return self._request("GET", "/api/v1/memories/search", params={"company_id": company_id, "q": q, "limit": limit})


def build_api(mode: str | None = None, base_url: str | None = None):
    selected = (mode or os.getenv("RECALLX_API_MODE", "mock")).strip().lower()
    if selected == "mock":
        from frontend.services.mock_api import MockAPI
        return MockAPI()
    if selected == "real":
        return HTTPAPIClient(base_url=base_url)
    raise ValueError("RECALLX_API_MODE must be either 'mock' or 'real'.")


def get_api():
    """Return one client per Streamlit session so mock feedback survives reruns."""
    import streamlit as st

    mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()
    base_url = os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
    signature = (mode, base_url)
    if st.session_state.get("_recallx_api_signature") != signature:
        st.session_state["_recallx_api"] = build_api(mode=mode, base_url=base_url)
        st.session_state["_recallx_api_signature"] = signature
    return st.session_state["_recallx_api"]
