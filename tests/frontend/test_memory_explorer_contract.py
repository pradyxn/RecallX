"""Regression checks for Memory Explorer's backend response assumptions."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (ROOT / "frontend" / "pages" / "3_Memory_Explorer.py").read_text(encoding="utf-8")


def test_history_view_uses_only_fields_returned_by_company_history_endpoint():
    assert '("title", "service_name", "environment", "status")' in SOURCE
    assert 'item.get("severity")' not in SOURCE
    assert 'item.get("category")' not in SOURCE
    assert 'item.get("confirmed_root_cause")' not in SOURCE
    assert 'item.get("resolution")' not in SOURCE


def test_incident_detail_view_reads_full_verification_fields_from_detail_endpoint():
    assert 'detail_incident.get("severity")' in SOURCE
    assert 'detail_incident.get("category")' in SOURCE
    assert 'detail_incident.get("root_cause_status")' in SOURCE
    assert 'detail_incident.get("confirmed_root_cause")' in SOURCE
    assert 'detail_incident.get("resolution")' in SOURCE
