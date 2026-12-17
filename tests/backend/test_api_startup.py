"""Fresh-clone API startup checks."""

from fastapi.testclient import TestClient

from backend.app.main import app


def test_startup_initializes_fresh_database_and_companies(tmp_path, monkeypatch):
    database_path = tmp_path / "fresh_recallx.db"
    monkeypatch.setenv("DATABASE_PATH", str(database_path))

    assert not database_path.exists()

    with TestClient(app) as client:
        response = client.get("/api/v1/companies")

    assert response.status_code == 200
    companies = response.json()["items"]
    assert {company["id"] for company in companies} == {"technova", "cloudworks"}
    assert database_path.exists()
