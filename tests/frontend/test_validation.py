import pytest

from frontend.services.validation import decode_log_upload, validate_incident_fields


def test_valid_manual_incident():
    errors = validate_incident_fields("technova", "DB timeout", "order-service", "production-simulated", "timeout")
    assert errors == {}


def test_required_fields_are_checked():
    errors = validate_incident_fields("bad-company", "", "", "", "")
    assert set(errors) == {"company_id", "title", "service_name", "environment", "content"}


def test_log_upload_decodes_utf8():
    assert decode_log_upload("incident.log", b"ERROR timeout") == "ERROR timeout"


def test_upload_rejects_other_extensions():
    with pytest.raises(ValueError, match="Unsupported file type"):
        decode_log_upload("incident.csv", b"a,b")


def test_upload_rejects_large_content():
    with pytest.raises(ValueError, match="too large"):
        decode_log_upload("incident.txt", b"12345", max_bytes=4)


def test_upload_rejects_invalid_utf8():
    with pytest.raises(ValueError, match="UTF-8"):
        decode_log_upload("incident.log", b"\xff\xfe")


def test_upload_rejects_binary_null_bytes():
    with pytest.raises(ValueError, match="binary"):
        decode_log_upload("incident.txt", b"a\x00b")
