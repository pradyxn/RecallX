# Configuration reference

Configuration is split by process. Keep Groq credentials, Hindsight credentials and Hindsight bank IDs in the backend environment only.

## Environment loading

| File / mechanism | Loaded by | Purpose |
|---|---|---|
| Root .env | backend/app/core/config.py via python-dotenv | Direct local backend configuration |
| .env.backend | scripts/dev.py or Docker Compose | Backend-only development/container settings |
| .env.frontend | scripts/dev.py or Docker Compose | Frontend-safe settings |
| Shell environment | Both processes | Overrides file values and supports manual startup |

Important distinctions:

- core/config.py loads the root .env file. It does not directly load .env.backend.
- scripts/dev.py explicitly reads .env.backend, falling back to .env, and passes that environment to Uvicorn.
- scripts/dev.py reads only an allowlist from .env.frontend and removes variables beginning with GROQ_ or HINDSIGHT_ before starting Streamlit.
- Docker Compose loads .env.backend into the backend container and .env.frontend into the frontend container.
- Streamlit does not automatically load the root .env file. Do not launch it with provider credentials in its process environment.

## Backend variables

| Variable | Required | Default | Description |
|---|---|---|---|
| RECALLX_API_MODE | No | mock | Backend mode. Allowed values: mock or live. Live mode requires GROQ_API_KEY at startup. |
| GROQ_API_KEY | Yes for live mode | Empty | Groq API credential. Never put this in frontend configuration. |
| GROQ_MODEL | No | openai/gpt-oss-120b | Model name passed to the Groq chat completion client. |
| HINDSIGHT_BASE_URL | For Hindsight operations | Empty | Hindsight service base URL. |
| HINDSIGHT_API_KEY | For Hindsight operations | Empty | Hindsight API credential. |
| HINDSIGHT_TECHNOVA_BANK_ID | For TechNova memory | Empty | Server-side bank ID selected for company ID technova. |
| HINDSIGHT_CLOUDWORKS_BANK_ID | For CloudWorks memory | Empty | Server-side bank ID selected for company ID cloudworks. |
| DATABASE_PATH | No | ./data/recallx.db | SQLite database path. Relative paths resolve under the repository root. |
| BACKEND_HOST | No | 127.0.0.1 | Uvicorn bind host used by scripts/dev.py. |
| BACKEND_PORT | No | 8000 | Uvicorn port used by scripts/dev.py. Must be an integer. |
| RECALLX_SHARED_ACCESS_TOKEN | No | Empty / disabled | Optional shared token. When non-empty, /api/* requests must include the same value in X-RecallX-Token. |

Hindsight variables are not required for the FastAPI process to start in live mode. If any Hindsight setting or either company bank ID is missing, startup logs a warning and investigations may continue without recalled memory. Memory search and retention operations that require missing configuration are unavailable. The health endpoint reports configuration presence, not a live connectivity probe.

## Frontend variables

| Variable | Required | Default | Description |
|---|---|---|---|
| RECALLX_API_MODE | No | mock | Frontend mode. Allowed values: mock or real. Use real to call FastAPI. |
| FRONTEND_BACKEND_URL | For real mode | http://127.0.0.1:8000 | Base URL for FastAPI. In Docker Compose this is http://backend:8000. |
| RECALLX_SHARED_ACCESS_TOKEN | No | Empty / disabled | Optional shared token sent as X-RecallX-Token. Must match the backend value. |
| RECALLX_ENABLE_DEMO_SEED | No | false | When true and frontend mode is real, exposes the guarded intake-only demo loader in Overview. The standalone seed script also requires this opt-in. |

## Environment examples

For the development launcher:

1. Copy .env.backend.example to .env.backend and fill backend provider settings.
2. Copy .env.frontend.example to .env.frontend.
3. Run python scripts/dev.py.

For Docker Compose, use the same two files, then run docker compose up --build. The frontend example uses a Docker service name for its backend URL.

For manual local startup, either set variables in each PowerShell terminal or use root .env for backend values and set frontend variables explicitly in the Streamlit terminal. The backend loads root .env automatically; the frontend does not.

## Shared-token behavior

The middleware checks paths starting with /api/. If RECALLX_SHARED_ACCESS_TOKEN is unset or blank, authentication is disabled. If set, all /api/* requests require X-RecallX-Token and use constant-time comparison. GET /healthz is not under /api/ and remains reachable without that header.

This is a single shared application token, not user identity, per-user authorization or role-based access control.

## Custom redaction patterns

PrivacyGuard accepts a custom_patterns mapping at construction time. Each mapping key becomes a normalized redaction label and each value is a regular expression. Invalid expressions, empty-matching patterns or invalid names fail scanner initialization. There is no environment variable for loading custom regex patterns in the current configuration module.
