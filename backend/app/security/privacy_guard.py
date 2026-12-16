"""Fail-closed Privacy Guard interface scaffold.

The baseline intentionally rejects all scans until the owned implementation is
added on feat/pradyun-frontend. Never replace this with a pass-through scanner.
"""

from dataclasses import dataclass


class PrivacyScanError(RuntimeError):
    """Raised when incident content cannot be safely scanned."""


@dataclass(frozen=True)
class RedactionResult:
    sanitized_text: str
    redactions_by_type: dict[str, int]
    total_redactions: int


class PrivacyGuard:
    """Fail-closed interface placeholder for the shared baseline."""

    def sanitize(self, text: str) -> RedactionResult:
        raise PrivacyScanError(
            "Privacy scanning is not initialized; incident processing was stopped."
        )
