"""Single REST adapter for live and synthetic RecallX modes."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx
import streamlit as st


class APIError(RuntimeError):
    """Safe, user-presentable error returned by the RecallX API."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        code: str = "INTERNAL_ERROR",
        details: dict | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.details = details or {}


@st.cache_resource(show_spinner=False, max_entries=8)
def _shared_http_client(
    base_url: str,
    timeout: float,
    access_token: str = "",
) -> httpx.Client:
    """Keep a bounded, connection-pooled HTTP client per process/config."""
    headers = {"Accept": "application/json"}
    if access_token:
        headers["X-RecallX-Token"] = access_token
    return httpx.Client(
        base_url=base_url,
        timeout=httpx.Timeout(timeout, connect=min(timeout, 5.0)),
        limits=httpx.Limits(
            max_connections=40,
            max_keepalive_connections=16,
            keepalive_expiry=30.0,
        ),
        headers=headers,
    )


class HTTPAPIClient:
    """HTTP adapter with short read timeouts and a long investigation budget."""

    mode = "real"

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float = 6.5,
        investigate_timeout: float = 90.0,
        client: httpx.Client | None = None,
        access_token: str | None = None,
    ):
        self.base_url = (
            base_url
            or os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000")
        ).rstrip("/")
        self.timeout = timeout
        self.investigate_timeout = max(75.0, investigate_timeout)
        self._client = client
        self.access_token = (
            access_token
            if access_token is not None
            else os.getenv("RECALLX_SHARED_ACCESS_TOKEN", "")
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict | None = None,
        params: dict | None = None,
    ) -> dict:
        method = method.upper()
        request_timeout = (
            self.investigate_timeout
            if path.endswith("/investigate")
            else self.timeout
        )
        client = self._client or _shared_http_client(
            self.base_url,
            self.timeout,
            self.access_token,
        )
        # Only idempotent reads are retried. POST is never replayed.
        attempts = 3 if method == "GET" else 1
        response = None

        for attempt in range(attempts):
            try:
                response = client.request(
                    method,
                    path,
                    json=json,
                    params=params,
                    timeout=request_timeout,
                )
                if (
                    method == "GET"
                    and response.status_code in {502, 503, 504}
                    and attempt < attempts - 1
                ):
                    time.sleep(0.15 * (2**attempt))
                    continue
                break
            except httpx.TimeoutException as exc:
                if attempt < attempts - 1:
                    time.sleep(0.15 * (2**attempt))
                    continue
                raise APIError(
                    "The backend request timed out. Check service health and retry.",
                    503,
                    "BACKEND_TIMEOUT",
                ) from exc
            except httpx.HTTPError as exc:
                if attempt < attempts - 1:
                    time.sleep(0.15 * (2**attempt))
                    continue
                raise APIError(
                    "The backend is unavailable. Check that FastAPI is running.",
                    503,
                    "BACKEND_UNAVAILABLE",
                ) from exc

        if response is None:
            raise APIError(
                "The backend did not return a response.",
                503,
                "BACKEND_UNAVAILABLE",
            )
        try:
            data = response.json() if response.content else {}
        except ValueError as exc:
            raise APIError(
                "The backend returned an invalid response.",
                response.status_code,
                "INVALID_UPSTREAM_RESPONSE",
            ) from exc

        if response.is_error:
            error = data.get("error", {}) if isinstance(data, dict) else {}
            raise APIError(
                error.get("message", "The backend request failed."),
                response.status_code,
                error.get("code", "API_REQUEST_FAILED"),
                error.get("details", {}),
            )
        if not isinstance(data, dict):
            raise APIError(
                "The backend response did not match the JSON object contract.",
                response.status_code,
                "INVALID_UPSTREAM_RESPONSE",
            )
        return data

    def health(self) -> dict:
        return self._request("GET", "/healthz")

    def get_companies(self) -> dict:
        return self._request("GET", "/api/v1/companies")

    def create_incident(self, payload: dict) -> dict:
        """Normalize the API's flat creation response to the mock envelope."""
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
        return self._request(
            "POST",
            f"/api/v1/incidents/{incident_id}/investigate",
            json=payload,
        )

    def start_investigation_job(self, incident_id: str, payload: dict) -> dict:
        return self._request(
            "POST",
            f"/api/v1/incidents/{incident_id}/investigate/jobs",
            json=payload,
        )

    def get_investigation_job(self, job_id: str) -> dict:
        return self._request("GET", f"/api/v1/investigations/{job_id}")

    def cancel_investigation_job(self, job_id: str) -> dict:
        return self._request("POST", f"/api/v1/investigations/{job_id}/cancel")

    def submit_feedback(self, incident_id: str, payload: dict) -> dict:
        return self._request(
            "POST",
            f"/api/v1/incidents/{incident_id}/feedback",
            json=payload,
        )

    def get_incident(self, incident_id: str) -> dict:
        return self._request("GET", f"/api/v1/incidents/{incident_id}")

    def list_incidents(
        self,
        company_id: str,
        limit: int = 50,
        offset: int = 0,
        q: str = "",
        status: str | None = None,
        severity: str | None = None,
        service: str | None = None,
        sort: str = "newest",
    ) -> dict:
        params = {
            key: value
            for key, value in {
                "limit": limit,
                "offset": offset,
                "q": q,
                "status": status,
                "severity": severity,
                "service": service,
                "sort": sort,
            }.items()
            if value is not None
        }
        return self._request(
            "GET",
            f"/api/v1/companies/{company_id}/incidents",
            params=params,
        )

    def search_memories(self, company_id: str, q: str, limit: int = 5) -> dict:
        return self._request(
            "GET",
            "/api/v1/memories/search",
            params={"company_id": company_id, "q": q, "limit": limit},
        )


def build_api(mode: str | None = None, base_url: str | None = None):
    """Build the selected adapter without importing backend code."""
    selected = (mode or os.getenv("RECALLX_API_MODE", "mock")).strip().lower()
    if selected == "mock":
        from frontend.services.mock_api import MockAPI
        return MockAPI()
    if selected == "real":
        return HTTPAPIClient(base_url=base_url)
    raise ValueError("RECALLX_API_MODE must be either 'mock' or 'real'.")


def get_api():
    """Return one API adapter per Streamlit session."""
    mode = os.getenv("RECALLX_API_MODE", "mock").strip().lower()
    base_url = os.getenv(
        "FRONTEND_BACKEND_URL", "http://127.0.0.1:8000"
    ).rstrip("/")
    access_token = os.getenv("RECALLX_SHARED_ACCESS_TOKEN", "")
    signature = (mode, base_url, access_token)
    if st.session_state.get("_recallx_api_signature") != signature:
        st.session_state["_recallx_api"] = build_api(
            mode=mode,
            base_url=base_url,
        )
        st.session_state["_recallx_api_signature"] = signature
    return st.session_state["_recallx_api"]


@st.cache_data(ttl=60, show_spinner=False)
def get_companies_cached(
    mode: str,
    base_url: str,
    access_token: str = "",
) -> list[dict[str, Any]]:
    """Cache company metadata for sixty seconds to avoid rerun request costs."""
    if mode == "real":
        result = HTTPAPIClient(
            base_url=base_url,
            access_token=access_token,
        ).get_companies()
    else:
        result = build_api(mode=mode, base_url=base_url).get_companies()
    return result.get("items", [])



@st.cache_data(ttl=8, show_spinner=False)
def get_incidents_cached(
    mode: str,
    base_url: str,
    company_id: str,
    limit: int = 10,
    offset: int = 0,
    q: str = "",
    status: str | None = None,
    severity: str | None = None,
    service: str | None = None,
    sort: str = "newest",
    access_token: str = "",
) -> dict[str, Any]:
    """Cache one company-scoped, filtered history page for eight seconds."""
    return HTTPAPIClient(
        base_url=base_url,
        access_token=access_token,
    ).list_incidents(
        company_id,
        limit=limit,
        offset=offset,
        q=q,
        status=status,
        severity=severity,
        service=service,
        sort=sort,
    )


def list_company_incidents(
    api,
    company_id: str,
    limit: int = 10,
    offset: int = 0,
    q: str = "",
    status: str | None = None,
    severity: str | None = None,
    service: str | None = None,
    sort: str = "newest",
) -> dict:
    """Read mock state directly and cache live paginated REST reads."""
    query = {
        "limit": limit,
        "offset": offset,
        "q": q,
        "status": status,
        "severity": severity,
        "service": service,
        "sort": sort,
    }
    if getattr(api, "mode", "mock") == "mock":
        return api.list_incidents(company_id, **query)
    return get_incidents_cached(
        "real",
        os.getenv("FRONTEND_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/"),
        company_id,
        **query,
        access_token=os.getenv("RECALLX_SHARED_ACCESS_TOKEN", ""),
    )


@st.cache_data(ttl=15, show_spinner=False)
def get_health_cached(
    mode: str,
    base_url: str,
    access_token: str = "",
) -> dict[str, Any]:
    """Cache service health briefly so status reads do not run every rerun."""
    if mode == "real":
        return HTTPAPIClient(
            base_url=base_url,
            access_token=access_token,
        ).health()
    result = build_api(mode=mode, base_url=base_url).health()
    return {
        **result,
        "mode": "mock",
        "db": {"status": "synthetic"},
        "groq": {"status": "synthetic"},
        "hindsight": {"status": "synthetic"},
        "checked_at": "Synthetic mock response",
    }
