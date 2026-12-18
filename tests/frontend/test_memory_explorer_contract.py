"""Regression checks for Memory Explorer's backend response assumptions."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (ROOT / "frontend" / "pages" / "3_Memory_Explorer.py").read_text(encoding="utf-8")


def test_history_view_uses_only_company_history_fields():
    for field in (
        'item.get("title")',
        'item.get("service_name")',
        'item.get("environment")',
        'item.get("severity")',
        'item.get("status")',
        'item.get("created_at")',
    ):
        assert field in SOURCE
    assert 'item.get("confirmed_root_cause")' not in SOURCE
    assert 'item.get("resolution")' not in SOURCE


def test_incident_detail_view_reads_verification_fields_from_detail_endpoint():
    assert 'incident.get("severity")' in SOURCE
    assert 'incident.get("root_cause_status")' in SOURCE
    assert 'incident.get("confirmed_root_cause")' in SOURCE
    assert 'incident.get("resolution")' in SOURCE
