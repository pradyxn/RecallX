"""Tests for company isolation, server-side filters and history pagination."""

from __future__ import annotations

from contextlib import contextmanager
import sqlite3

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.routes import incidents


def _history_client(monkeypatch):
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE incidents (
            id TEXT,
            company_id TEXT,
            title TEXT,
            service_name TEXT,
            environment TEXT,
            created_at TEXT,
            status TEXT,
            severity TEXT
        )
        """
    )
    connection.executemany(
        """
        INSERT INTO incidents (
            id, company_id, title, service_name, environment,
            created_at, status, severity
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            ("t-1", "technova", "Order timeout A", "order-service", "prod", "2026-01-03", "unresolved", "high"),
            ("t-2", "technova", "Order timeout B", "order-service", "prod", "2026-01-02", "unresolved", "high"),
            ("t-3", "technova", "Cache warning", "cache-service", "prod", "2026-01-01", "resolved", "low"),
            ("c-1", "cloudworks", "Payment gateway 502", "payment-api", "prod", "2026-01-04", "unresolved", "critical"),
        ],
    )
    connection.commit()

    @contextmanager
    def fake_connection():
        yield connection

    monkeypatch.setattr(incidents, "get_connection", fake_connection)
    application = FastAPI()
    application.include_router(incidents.router, prefix="/api/v1")
    return TestClient(application), connection


def test_company_incident_history_filters_then_paginates_with_total(monkeypatch):
    client, connection = _history_client(monkeypatch)
    try:
        response = client.get(
            "/api/v1/companies/technova/incidents",
            params={
                "limit": 1,
                "offset": 1,
                "status": "unresolved",
                "severity": "high",
                "service": "order-service",
                "sort": "oldest",
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["total"] == 2
        assert len(payload["items"]) == 1
        assert payload["items"][0]["id"] == "t-1"
        assert payload["items"][0]["severity"] == "high"
    finally:
        connection.close()


def test_company_incident_history_search_never_crosses_company_boundary(monkeypatch):
    client, connection = _history_client(monkeypatch)
    try:
        response = client.get(
            "/api/v1/companies/technova/incidents",
            params={"q": "Payment", "limit": 10},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["total"] == 0
        assert payload["items"] == []
    finally:
        connection.close()
