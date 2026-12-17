# RecallX Architecture

## System overview

RecallX is an AI-assisted incident response and engineering-memory platform. It combines a Streamlit user interface, a FastAPI service, Groq-powered investigation analysis, SQLite application records, and Hindsight persistent memory.

The frontend and backend are integrated in the `main` branch. The configured Groq and Hindsight APIs are connected, and the live application workflow has been exercised. Mock mode remains available as a separate development and demonstration path.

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
7. The backend stores application state and returns the investigation result to the frontend. A suggested root cause remains unconfirmed until the engineer verifies it.
8. The engineer records a recommendation outcome. SQLite saves the feedback first; eligible feedback is then sent to Hindsight for retention.

## Component responsibilities

### Streamlit frontend

Owns user interaction, pages, UI state, upload validation, API client, mock API, and presentation. `RECALLX_API_MODE=mock` uses synthetic in-process data for independent frontend work. `RECALLX_API_MODE=real` calls the FastAPI backend. The frontend never receives Groq or Hindsight credentials or raw memory-bank IDs.

### FastAPI backend

Owns API routes, request validation, company-to-bank mapping, orchestration, database operations, Groq calls, Hindsight calls, privacy enforcement, and feedback persistence. Backend mode is configured with `RECALLX_API_MODE=live`.

### Privacy Guard

Located at `backend/app/security/privacy_guard.py`. It redacts supported email, IPv4, password-assignment, API-key/bearer-token, and configured custom-regex patterns. A scan failure raises `PrivacyScanError` and stops incident processing. This is a regex-based privacy layer, not a guarantee that every possible secret will be detected.

**Outstanding feedback-path hardening:** the current Hindsight retention method includes engineer-entered `reason`, `confirmed_root_cause`, `resolution`, and `modified_recommendation` values without applying Privacy Guard to those values again. They must be sanitized before Hindsight retention. Avoid entering secrets or personal data in feedback until that is fixed.

### Groq

Receives sanitized incident context and returns structured investigation analysis. Its output is treated as hypotheses and guidance. A model-suggested root cause remains unconfirmed until an engineer verifies it.

### Hindsight

Stores persistent engineering knowledge and supports retrieval. TechNova and CloudWorks each use a distinct bank ID held in server-side environment configuration. The frontend and request body never receive or select a raw bank ID. The pinned Python client is `hindsight-client==1.3.2`.

### SQLite

The authoritative application store for incident records, recommendations, feedback, status, and verification state. Incident content is stored in sanitized form. Feedback is recorded before the backend attempts Hindsight retention, so a memory-service failure does not erase the application feedback record.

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

## Validation

The latest recorded main-branch quality workflow completed successfully. The final integration PR reports 132 passing automated tests, Python compilation, and Git whitespace checks. Live Groq and Hindsight connectivity has also been exercised in the configured application environment. For a new environment, repeat provider-backed smoke tests and verify actual recall, retention, company scoping, and SQLite persistence after restart.
