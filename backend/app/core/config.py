
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


# Locate the RecallX project root
PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Load private environment variables from RecallX/.env
load_dotenv(PROJECT_ROOT / ".env")


def optional_env(name: str) -> str | None:
    """Read an optional environment variable safely."""

    value = os.getenv(name)

    if value is None or not value.strip():
        return None

    return value.strip()


@dataclass(frozen=True)
class Settings:
    """Central configuration for the RecallX backend."""

    # Groq configuration
    groq_api_key: str | None = field(default=None, repr=False)
    groq_model: str = "openai/gpt-oss-120b"

    # Hindsight configuration
    hindsight_base_url: str | None = None
    hindsight_api_key: str | None = field(default=None, repr=False)
    hindsight_technova_bank_id: str | None = field(
        default=None, repr=False
    )
    hindsight_cloudworks_bank_id: str | None = field(
        default=None, repr=False
    )

    # Database configuration
    database_path: Path = PROJECT_ROOT / "data" / "recallx.db"

    # Backend configuration
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000

    # Frontend connection
    frontend_backend_url: str = "http://127.0.0.1:8000"

    # Development mode
    api_mode: str = "mock"

    @classmethod
    def from_environment(cls) -> "Settings":
        """Create settings from environment variables."""

        database_value = Path(
            os.getenv("DATABASE_PATH", "./data/recallx.db")
        ).expanduser()

        if not database_value.is_absolute():
            database_value = PROJECT_ROOT / database_value

        try:
            backend_port = int(
                os.getenv("BACKEND_PORT", "8000")
            )
        except ValueError as exc:
            raise ValueError(
                "BACKEND_PORT must be a valid integer."
            ) from exc

        api_mode = os.getenv(
            "RECALLX_API_MODE", "mock"
        ).strip().lower()

        if api_mode not in {"mock", "live"}:
            raise ValueError(
                "RECALLX_API_MODE must be 'mock' or 'live'."
            )

        return cls(
            groq_api_key=optional_env("GROQ_API_KEY"),
            groq_model=os.getenv(
                "GROQ_MODEL", "openai/gpt-oss-120b"
            ).strip(),
            hindsight_base_url=optional_env(
                "HINDSIGHT_BASE_URL"
            ),
            hindsight_api_key=optional_env(
                "HINDSIGHT_API_KEY"
            ),
            hindsight_technova_bank_id=optional_env(
                "HINDSIGHT_TECHNOVA_BANK_ID"
            ),
            hindsight_cloudworks_bank_id=optional_env(
                "HINDSIGHT_CLOUDWORKS_BANK_ID"
            ),
            database_path=database_value,
            backend_host=os.getenv(
                "BACKEND_HOST", "127.0.0.1"
            ).strip(),
            backend_port=backend_port,
            frontend_backend_url=os.getenv(
                "FRONTEND_BACKEND_URL",
                "http://127.0.0.1:8000",
            ).strip(),
            api_mode=api_mode,
        )


def get_settings() -> Settings:
    """Return the current RecallX configuration."""

    return Settings.from_environment()
