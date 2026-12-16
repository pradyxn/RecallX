# RecallX Architecture

## System boundary

RecallX consists of two independently runnable applications: a Streamlit frontend and a FastAPI backend. The frontend communicates with the backend through HTTP REST endpoints under `/api/v1`. Streamlit pages do not import backend database, Groq, or Hindsight implementation modules.

## Request path

1. An engineer selects TechNova or CloudWorks and enters incident metadata and log content in Streamlit.
2. For a file upload, Streamlit validates the `.log`/`.txt` extension, UTF-8 encoding, and local upload-size limit, then forwards text using the incident submission JSON contract.
3. FastAPI invokes the backend Privacy Guard before persistence or any external AI/memory call.
4. The backend stores sanitized content only. Raw incident content must not be written to SQLite, logs, Groq, or Hindsight.
5. Groq produces structured hypotheses, possible causes, evidence, severity, and investigation steps. These hypotheses remain unconfirmed until an engineer verifies them.
6. When Memory is ON, the backend resolves the selected company ID to its server-configured Hindsight bank and retrieves relevant memories. When OFF, no historical retrieval or injection occurs.
7. The backend returns analysis, recalled memories, relevance explanations, and pending recommendations through the fixed API contract.
8. The engineer records an outcome. SQLite records workflow state; relevant feedback is retained in Hindsight through the backend service.

## Component responsibilities

### Streamlit frontend

Owns user interaction, pages, UI state, API client, mock API, and presentation. `RECALLX_API_MODE=mock` uses synthetic in-process data for independent frontend work. `RECALLX_API_MODE=real` uses FastAPI. The frontend never receives Groq or Hindsight credentials.

### FastAPI backend

Owns API routes, request validation, company-to-memory-bank mapping, orchestration, database operations, Groq calls, Hindsight calls, privacy enforcement, and feedback persistence. Backend API implementations are maintained by Maitreyi, except the Privacy Guard module owned by Pradyun.

### Privacy Guard

Located at `backend/app/security/privacy_guard.py`. It redacts email addresses, IPv4 addresses, password assignments, API-key patterns, and configured custom regex patterns. A scan failure raises `PrivacyScanError` and stops the workflow. Regex scanning is a basic privacy layer, not a guarantee against every possible secret.

### Groq

Receives sanitized incident context and returns structured analysis. A model-suggested root cause is always unconfirmed until an engineer provides verification.

### Hindsight

Stores persistent engineering knowledge and supports retrieval. TechNova and CloudWorks each use a distinct bank ID held in server-side environment configuration. The frontend and request body never receive or select a raw bank ID. SDK imports and methods must be verified from official documentation before implementation.

### SQLite

Authoritative for application incident records, recommendations, feedback, status, and verification state. It stores sanitized incident content only.

## Company isolation

The frontend sends only `company_id` (`technova` or `cloudworks`). The backend validates the ID and selects the corresponding bank from server-side configuration. It must not trust a memory-bank ID supplied by a caller. Memory search/history screens retain the company scope in every request and never merge records across companies.

## Human control

RecallX provides investigation guidance, not autonomous remediation. The engineer decides which steps to perform and records whether a recommendation was successful, rejected, modified, attempted unsuccessfully, or not investigated. Rejection is not automatically treated as proof of technical failure; `not_investigated` is never stored as a failed recommendation.
