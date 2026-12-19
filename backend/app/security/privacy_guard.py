
"""Regex-based Privacy Guard for sanitized incident content.

This is a basic privacy layer, not a guarantee that every possible secret can
be detected. A scan failure always raises PrivacyScanError (fail closed).
"""

from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import re
from typing import Mapping


class PrivacyScanError(RuntimeError):
    """Raised when incident content cannot be safely scanned."""


@dataclass(frozen=True)
class RedactionResult:
    sanitized_text: str
    redactions_by_type: dict[str, int]
    total_redactions: int


class PrivacyGuard:
    """Sanitize common secret patterns before content leaves the backend.

    Args:
        custom_patterns: Mapping of a stable redaction type to a regex. A match
            is replaced with ``[REDACTED:<TYPE>]``. Invalid patterns fail the
            scanner at construction time so the caller cannot silently bypass
            the privacy layer.
    """

    _EMAIL = re.compile(
        r"(?<![\w.+-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.-])",
        re.IGNORECASE,
    )

    _IPV4 = re.compile(
        r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])"
    )

    _PASSWORD = re.compile(
        r"(?i)([\"']?\b(?:password|passwd|pwd)[\"']?\s*[=:]\s*)"
        r"(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
    )

    _KEY_ASSIGNMENT = re.compile(
        r"(?i)([\"']?\b(?:api[_-]?key|access[_-]?token|secret[_-]?key|"
        r"client[_-]?secret|authorization)[\"']?\s*[=:]\s*)"
        r"(?:(?:Bearer|Token)\s+)?(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)"
    )

    _KNOWN_TOKEN = re.compile(
        r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{20,}|"
        r"AIza[0-9A-Za-z_-]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})\b"
    )

    _BEARER_TOKEN = re.compile(
        r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{16,}"
    )

    # Detect PEM-style private-key blocks, including RSA, EC and other types.
    _PRIVATE_KEY = re.compile(
        r"-----BEGIN ([A-Z0-9 ]*PRIVATE KEY)-----"
        r"[\s\S]*?"
        r"-----END \1-----"
    )

    def __init__(self, custom_patterns: Mapping[str, str] | None = None) -> None:
        self._custom_patterns: list[tuple[str, re.Pattern[str]]] = []

        try:
            for name, expression in (custom_patterns or {}).items():
                if not isinstance(name, str) or not name.strip():
                    raise ValueError("Custom pattern names must be non-empty strings.")

                if not isinstance(expression, str) or not expression:
                    raise ValueError("Custom pattern expressions must be non-empty strings.")

                normalized_name = re.sub(
                    r"[^A-Za-z0-9_]+", "_", name.strip()
                ).strip("_").upper()

                if not normalized_name:
                    raise ValueError(
                        "Custom pattern names must contain letters or digits."
                    )

                compiled = re.compile(expression)

                if compiled.search("") is not None:
                    raise ValueError("Custom pattern must not match an empty string.")

                self._custom_patterns.append((normalized_name.lower(), compiled))

        except Exception:
            raise PrivacyScanError(
                "Privacy Guard could not initialize its configured patterns."
            ) from None

    @staticmethod
    def _increment(
        counts: dict[str, int],
        kind: str,
        amount: int = 1,
    ) -> None:
        counts[kind] = counts.get(kind, 0) + amount

    def _apply_patterns(self, text: str) -> tuple[str, dict[str, int]]:
        counts: dict[str, int] = {}

        def replace_secret(
            match: re.Match[str],
            kind: str,
            prefix_groups: int = 0,
        ) -> str:
            if prefix_groups:
                prefix = "".join(
                    match.group(index) or ""
                    for index in range(1, prefix_groups + 1)
                )
                replacement = prefix + f"[REDACTED:{kind.upper()}]"
            else:
                replacement = f"[REDACTED:{kind.upper()}]"

            self._increment(counts, kind)
            return replacement

        # Private keys must be redacted as complete blocks.
        text = self._PRIVATE_KEY.sub(
            lambda match: replace_secret(match, "private_key"),
            text,
        )

        # Assignment-like secrets first, so embedded email/key-shaped strings
        # are counted once as the credential value rather than twice.
        text = self._PASSWORD.sub(
            lambda match: replace_secret(match, "password", 1),
            text,
        )

        text = self._KEY_ASSIGNMENT.sub(
            lambda match: replace_secret(match, "api_key", 1),
            text,
        )

        text = self._KNOWN_TOKEN.sub(
            lambda match: replace_secret(match, "api_key"),
            text,
        )

        text = self._BEARER_TOKEN.sub(
            lambda match: replace_secret(match, "api_key"),
            text,
        )

        text = self._EMAIL.sub(
            lambda match: replace_secret(match, "email"),
            text,
        )

        def redact_ip(match: re.Match[str]) -> str:
            candidate = match.group(0)

            try:
                ipaddress.IPv4Address(candidate)
            except ipaddress.AddressValueError:
                return candidate

            self._increment(counts, "ip")
            return "[REDACTED:IP]"

        text = self._IPV4.sub(redact_ip, text)

        for kind, pattern in self._custom_patterns:
            text = pattern.sub(
                lambda match, label=kind: replace_secret(match, label),
                text,
            )

        return text, counts

    def sanitize(self, text: str) -> RedactionResult:
        """Return sanitized text and per-type counts; never pass raw input on error."""

        if not isinstance(text, str):
            raise PrivacyScanError(
                "Privacy scanning failed; incident processing was stopped."
            )

        try:
            sanitized_text, counts = self._apply_patterns(text)
            total = sum(counts.values())

            return RedactionResult(
                sanitized_text=sanitized_text,
                redactions_by_type=dict(counts),
                total_redactions=total,
            )

        except PrivacyScanError:
            raise

        except Exception:
            # Do not chain exceptions: a third-party regex/runtime exception
            # must not accidentally expose the original input in traceback text.
            raise PrivacyScanError(
                "Privacy scanning failed; incident processing was stopped."
            ) from None
