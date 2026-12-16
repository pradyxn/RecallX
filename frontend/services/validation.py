"""Input validation helpers shared by the Streamlit pages and tests."""

from pathlib import PurePath

MAX_UPLOAD_BYTES = 1_000_000  # 1 MB; backend must enforce its own limit too.
ALLOWED_LOG_SUFFIXES = {".log", ".txt"}


def validate_incident_fields(
    company_id: str,
    title: str,
    service_name: str,
    environment: str,
    content: str,
) -> dict[str, str]:
    """Return field-name -> safe validation message for invalid submissions."""
    errors: dict[str, str] = {}
    if company_id not in {"technova", "cloudworks"}:
        errors["company_id"] = "Select a valid company."
    if not title.strip():
        errors["title"] = "Incident title is required."
    if not service_name.strip():
        errors["service_name"] = "Service name is required."
    if not environment.strip():
        errors["environment"] = "Environment is required."
    if not content.strip():
        errors["content"] = "Provide log content or upload a supported file."
    return errors


def decode_log_upload(
    filename: str,
    content: bytes,
    max_bytes: int = MAX_UPLOAD_BYTES,
) -> str:
    """Validate and decode a .log/.txt upload without storing it on disk."""
    suffix = PurePath(filename or "").suffix.lower()
    if suffix not in ALLOWED_LOG_SUFFIXES:
        raise ValueError("Unsupported file type. Upload a .log or .txt file.")
    if not isinstance(content, (bytes, bytearray)):
        raise ValueError("The uploaded file could not be read safely.")
    if len(content) > max_bytes:
        raise ValueError(f"File is too large. Maximum allowed size is {max_bytes:,} bytes.")
    if not content:
        raise ValueError("The uploaded file is empty.")
    try:
        decoded = bytes(content).decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("The file is not valid UTF-8 text. Re-save it as UTF-8 and retry.") from exc
    if "\x00" in decoded:
        raise ValueError("The uploaded file appears to contain binary data, not text.")
    if not decoded.strip():
        raise ValueError("The uploaded file does not contain any log text.")
    return decoded
