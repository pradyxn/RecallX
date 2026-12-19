
"""Synthetic tests for the backend Privacy Guard."""

import pytest

from backend.app.security.privacy_guard import PrivacyGuard, PrivacyScanError


@pytest.fixture
def guard():
    return PrivacyGuard()


def test_redacts_email(guard):
    result = guard.sanitize("contact=user@example.test")
    assert "user@example.test" not in result.sanitized_text
    assert "[REDACTED:EMAIL]" in result.sanitized_text
    assert result.redactions_by_type["email"] == 1


def test_redacts_ipv4(guard):
    result = guard.sanitize("upstream=192.0.2.10")
    assert "192.0.2.10" not in result.sanitized_text
    assert "[REDACTED:IP]" in result.sanitized_text
    assert result.redactions_by_type["ip"] == 1


def test_redacts_password_assignment(guard):
    result = guard.sanitize("password=synthetic-password-123")
    assert "synthetic-password-123" not in result.sanitized_text
    assert "[REDACTED:PASSWORD]" in result.sanitized_text


def test_redacts_api_key(guard):
    result = guard.sanitize("api_key=synthetic-api-key-value")
    assert "synthetic-api-key-value" not in result.sanitized_text
    assert "[REDACTED:API_KEY]" in result.sanitized_text


def test_redacts_multiple_secrets(guard):
    result = guard.sanitize(
        "email=user@example.test ip=198.51.100.22 "
        "password=secret-value api_key=key-value"
    )
    assert result.total_redactions == 4
    assert set(result.redactions_by_type) == {
        "email", "ip", "password", "api_key"
    }


def test_leaves_ordinary_text_unchanged(guard):
    original = "INFO order-service completed request request_id=req-123"
    result = guard.sanitize(original)
    assert result.sanitized_text == original
    assert result.total_redactions == 0


def test_custom_pattern(guard):
    custom_guard = PrivacyGuard(
        custom_patterns={"customer_ref": r"\bCUST-[0-9]{6}\b"}
    )
    result = custom_guard.sanitize("customer=CUST-123456")
    assert "CUST-123456" not in result.sanitized_text
    assert "[REDACTED:CUSTOMER_REF]" in result.sanitized_text
    assert result.redactions_by_type["customer_ref"] == 1


def test_malformed_input_fails_closed(guard):
    with pytest.raises(PrivacyScanError):
        guard.sanitize(None)  # type: ignore[arg-type]


def test_scanner_failure_fails_closed(monkeypatch):
    guard = PrivacyGuard()
    monkeypatch.setattr(
        guard,
        "_apply_patterns",
        lambda text: (_ for _ in ()).throw(RuntimeError("synthetic failure")),
    )
    with pytest.raises(PrivacyScanError):
        guard.sanitize("password=synthetic-secret")


def test_invalid_custom_regex_fails_closed_at_initialization():
    with pytest.raises(PrivacyScanError):
        PrivacyGuard(custom_patterns={"bad": "[unterminated"})


def test_redacts_quoted_json_password_and_api_key(guard):
    result = guard.sanitize(
        '{"password":"synthetic-password", '
        '"api_key":"synthetic-api-token"}'
    )
    assert "synthetic-password" not in result.sanitized_text
    assert "synthetic-api-token" not in result.sanitized_text
    assert result.redactions_by_type["password"] == 1
    assert result.redactions_by_type["api_key"] == 1


def test_redacts_bearer_token(guard):
    token = "syntheticBearerTokenValue123456"
    result = guard.sanitize(f"Authorization: Bearer {token}")
    assert token not in result.sanitized_text
    assert result.redactions_by_type["api_key"] == 1


def test_custom_pattern_cannot_match_empty_string():
    with pytest.raises(PrivacyScanError):
        PrivacyGuard(custom_patterns={"empty": r".*"})


def test_redacts_private_key_block(guard):
    private_key = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "synthetic-private-key-content\n"
        "-----END RSA PRIVATE KEY-----"
    )

    result = guard.sanitize(f"config={private_key}")

    assert "synthetic-private-key-content" not in result.sanitized_text
    assert "BEGIN RSA PRIVATE KEY" not in result.sanitized_text
    assert result.redactions_by_type["private_key"] == 1
