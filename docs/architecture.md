# RecallX Architecture

## System overview

RecallX is an AI-assisted incident response and engineering-memory platform. It combines a Streamlit user interface, a FastAPI service, Groq-powered investigation analysis, SQLite application records, and Hindsight persistent memory.

The integrated `main` branch is the source for the realtime-ready polish branch. The frontend and backend preserve the shared REST boundary. Mock mode remains available as a separate, clearly labelled development and demonstration path.

## High-level request flow

```text
Engineer
  |
  v
Streamlit UI
  |
  | HTTP REST (/api/v1)
  v
FastAPI backend
  |
  +--> Validate request and company
  |
  +--> Privacy Guard
  |       |
  |       +--> Fail closed if scanning fails
  |
  +--> SQLite: persist sanitized incident
  |
  +--> Hindsight: recall company-scoped history (Memory ON)
  |
  +--> Groq: generate structured investigation
  |
  +--> SQLite: persist analysis and recommendations
  |
  +--> Engineer feedback
          |
          +--> SQLite: save workflow outcome
          |
          +--> Hindsight: retain eligible learning
```

## Request lifecycle

1. The engineer selects TechNova or CloudWorks and enters incident metadata and log content in Streamlit.
2. For file uploads, the frontend validates the `.log` or `.txt` extension, UTF-8 encoding, and upload-size limit before submitting the text through the API contract.
3. FastAPI validates the request and invokes the backend Privacy Guard on incident content.
4. Successfully sanitized incident content is stored in SQLite and is used for external AI and memory operations. If scanning fails, the request is stopped.
5. When Memory is ON, the backend resolves the approved company identifier to its server-configured Hindsight bank and retrieves historical memories. When Memory is OFF, recall is skipped and no historical context is injected.
6. Groq receives the sanitized incident context and any retrieved historical context, then returns structured hypotheses, evidence, severity, investigation steps, and recommendations.
7. Streamlit queues an additive background investigation job and polls its status endpoint. FastAPI reports the actual service stages (sanitizing, recalling memory, analysing, and ranking hypotheses); the existing synchronous endpoint remains available for compatibility. A suggested root cause remains unconfirmed until the engineer verifies it.
8. The engineer records a recommendation outcome. SQLite saves the feedback first; eligible feedback is then sent to Hindsight for retention.

## Component responsibilities

### Streamlit frontend

Owns user interaction, pages, UI state, upload validation, API client, mock API, and presentation. `RECALLX_API_MODE=mock` uses synthetic in-process data for independent frontend work. `RECALLX_API_MODE=real` calls the FastAPI backend. The frontend never receives Groq or Hindsight credentials or raw memory-bank IDs.

### FastAPI backend

Owns API routes, request validation, company-to-bank mapping, orchestration, database operations, Groq calls, Hindsight calls, privacy enforcement, and feedback persistence. Backend mode is configured with `RECALLX_API_MODE=live`.

### Privacy Guard

Located at `backend/app/security/privacy_guard.py`. It redacts supported email, IPv4, password-assignment, API-key/bearer-token, and configured custom-regex patterns. A scan failure raises `PrivacyScanError` and stops incident processing. This is a regex-based privacy layer, not a guarantee that every possible secret will be detected.

**Feedback path:** engineer-entered `reason`, `confirmed_root_cause`, `resolution`, and `modified_recommendation` values are scanned before SQLite persistence and Hindsight retention. The path fails closed on scanner exceptions or invalid redaction results.

### Groq

Receives sanitized incident context and returns structured investigation analysis. Its output is treated as hypotheses and guidance. A model-suggested root cause remains unconfirmed until an engineer verifies it.

### Hindsight

Stores persistent engineering knowledge and supports retrieval. TechNova and CloudWorks each use a distinct bank ID held in server-side environment configuration. The frontend and request body never receive or select a raw bank ID. The pinned Python client is `hindsight-client==1.3.2`.

### SQLite

The authoritative application store for incident records, recommendations, feedback, status, and verification state. SQLite uses WAL mode, a bounded busy timeout, and indexes for company/date and incident lookups. Incident content and feedback fields are stored in sanitized form. Feedback is recorded before the backend attempts Hindsight retention, so a memory-service failure does not erase the application feedback record.

## Company isolation

The frontend sends only `company_id` (`technova` or `cloudworks`). The backend validates the identifier and selects the corresponding bank from server-side configuration. It must not trust a memory-bank ID supplied by a caller. Memory search/history requests preserve company scope and must not merge records across companies.

## Feedback semantics

The five supported outcomes are:

- `confirmed_success` — engineer-confirmed successful recommendation and resolution.
- `rejected` — recommendation declined; rejection alone does not prove technical incorrectness.
- `attempted_failed` — attempted action did not resolve the incident; preserve its conditions.
- `modified` — engineer changed the recommended action.
- `not_investigated` — not tested and never retained as a failure.

## Human control and operational boundaries

RecallX provides investigation assistance, not autonomous remediation. Engineers decide which steps to perform and record the outcome. AI hypotheses and retrieved historical memories are contextual evidence, not proof. The bundled demo data is synthetic, and the application does not connect to production services or execute production changes.

## Realtime jobs and access control

The new investigation job API is additive. POST /api/v1/incidents/{id}/investigate/jobs creates a process-local job, GET /api/v1/investigations/{job_id} returns stage/progress/result, and POST /api/v1/investigations/{job_id}/cancel requests cooperative cancellation. An active provider request is not forcibly interrupted; cancellation is checked at stage boundaries before database persistence. Job state is in process memory and is cleared on backend restart, so a distributed job store is required for multi-replica deployment.

Request middleware adds an X-Request-ID response header and emits structured method/path/status/duration logs without request bodies. /healthz reports database, Groq and Hindsight configuration separately without exposing credentials. An optional RECALLX_SHARED_ACCESS_TOKEN protects /api/* routes with X-RecallX-Token; leave it unset to disable the local-development gate.

## Validation

The latest recorded main-branch workflow passed before this polish branch. This branch must be validated independently with `python -m pytest -q tests`, `python scripts/run_checks.py`, and its GitHub Actions run. Those checks do not prove that live Groq/Hindsight credentials work; repeat provider-backed smoke tests on the target deployment.
