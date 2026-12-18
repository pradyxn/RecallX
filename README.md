# RecallX — AI-Powered Incident Response & Learning Platform

RecallX helps engineering teams investigate recurring software incidents without losing the operational knowledge gained from previous investigations. It combines structured AI-assisted analysis, engineer-verified feedback, and persistent semantic memory powered by [Hindsight](https://github.com/vectorize-io/hindsight).

The application is integrated across a Streamlit frontend, a FastAPI backend, Groq for investigation analysis, SQLite for application records, and Hindsight for long-term retrieval and learning.

> **Project status:** The frontend and backend are merged into `main`. The Groq and Hindsight API configuration is connected, and the live application workflow has been exercised successfully. Automated CI also passes. See [Validation](#validation-and-project-status) for the distinction between automated tests and live service checks.

## Why RecallX exists

Incident response often requires engineers to read logs, trace requests, inspect configuration, compare deployments, and test possible causes. The same investigation may be repeated when earlier findings are buried in tickets, documents, or individual knowledge.

RecallX turns an incident into a structured investigation and gives future investigations access to relevant, company-scoped historical outcomes. It is designed to assist engineers—not replace their judgment or execute production changes.

## What it does

- Accepts incidents entered manually or uploaded as `.log` and `.txt` files.
- Uses a backend Privacy Guard to redact common sensitive patterns, including email addresses, IPv4 addresses, password assignments, API-key patterns, bearer tokens, and configured custom regex patterns.
- Uses Groq to generate structured incident analysis, possible causes, severity, evidence, investigation steps, and recommendations.
- Retrieves historical engineering knowledge from Hindsight when Memory is enabled.
- Keeps TechNova and CloudWorks memory banks separately configured and selected by the backend.
- Records engineer feedback using five distinct outcomes: confirmed success, rejected, attempted but unsuccessful, modified, and not investigated.
- Provides incident history, an AI Investigation workspace, Memory Explorer, and Memory ON/OFF evaluation.
- Includes a clearly labelled mock mode for development and demonstrations without live provider calls.

All bundled demonstration incidents are synthetic. RecallX does not connect to production infrastructure, execute recommendations, or perform autonomous remediation.

## Architecture

```text
Engineer
   |
   v
Streamlit frontend
   |  REST API (/api/v1)
   v
FastAPI backend
   |--------------------|
   |                    |
   v                    v
Privacy Guard         SQLite
   |               incidents,
   |               recommendations,
   |               feedback and status
   |
   |--------------------------|
   |                          |
   v                          v
Groq                     Hindsight
AI investigation         persistent memory
                         and retrieval
```

### Frontend

The Streamlit application owns the user interface, navigation, page state, upload validation, API adapter, mock mode, and presentation. The workspace includes incident submission, AI investigation, Memory Explorer, incident history, and supporting overview functionality.

The frontend communicates with the backend through the shared REST contract in [`contracts/api_contract.md`](contracts/api_contract.md). It must not import backend database, Groq, or Hindsight implementation modules and must never receive provider credentials or raw Hindsight bank IDs.

### Backend

The FastAPI application owns request validation, API routes, incident orchestration, company-to-bank mapping, SQLite persistence, Privacy Guard enforcement, Groq calls, Hindsight calls, and feedback retention.

### Data and service responsibilities

| Component | Responsibility |
|---|---|
| Streamlit | User interface, workflow state, upload validation, API client, mock mode |
| FastAPI | REST API, validation, orchestration, provider integration and access boundaries |
| Privacy Guard | Regex-based redaction of supported sensitive patterns; fail-closed scanning |
| Groq | Structured hypotheses and investigation guidance from sanitized incident content |
| SQLite | Authoritative incident, recommendation, feedback, and verification records |
| Hindsight | Persistent semantic memory and retrieval of historical engineering outcomes |

SQLite and Hindsight have different responsibilities: SQLite is the application's source of truth; Hindsight is the memory and retrieval layer. An AI-generated cause remains unconfirmed until an engineer verifies it.

### Company-scoped memory

RecallX supports two demonstration companies:

- **TechNova** — online order handling.
- **CloudWorks** — cloud services, APIs, and infrastructure.

The client sends only the approved company identifier (`technova` or `cloudworks`). The backend resolves that identifier to the corresponding Hindsight bank using server-side environment configuration. Clients cannot choose arbitrary bank IDs.

When Memory is ON, the backend retrieves historical context from the selected company's bank and supplies it to the investigation. When Memory is OFF, retrieval is skipped and no historical memory is injected into the AI analysis.

## Feedback and learning loop

After reviewing a recommendation, the engineer records one of five outcomes:

| Outcome | Meaning |
|---|---|
| `confirmed_success` | The engineer verified the recommendation and its resolution |
| `rejected` | The engineer declined the recommendation; this alone does not prove it was technically wrong |
| `attempted_failed` | The attempted action did not resolve this incident |
| `modified` | The engineer changed the proposed action |
| `not_investigated` | The recommendation was not tested and is not stored as a failure |

Feedback is written to SQLite before the service attempts Hindsight retention. A Hindsight retention failure does not erase the application's saved feedback. Retained outcomes include incident and service context so that a failed attempt is not treated as a universal rule.

**Feedback privacy:** the backend Privacy Guard sanitizes `reason`, `confirmed_root_cause`, `resolution`, and `modified_recommendation` before feedback is persisted to SQLite or retained in Hindsight. Scanning fails closed: if it errors or returns invalid redaction metadata, feedback is not stored and Hindsight is not called. Regex scanning is a basic detection layer and cannot guarantee discovery of every secret format.

## Technology stack

- Python 3.11+
- Streamlit
- FastAPI, Uvicorn, and Pydantic
- Groq API
- Hindsight with `hindsight-client==1.3.2`
- SQLite
- HTTPX and pytest

The Hindsight SDK version is pinned in [`requirements.txt`](requirements.txt). See the [Hindsight Python SDK documentation](https://docs.hindsight.ai/cloud/python-sdk/).

## Installation

Use Python 3.11 or newer.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS / Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Add the backend provider configuration to the root `.env` file. Never commit `.env`, database files, API keys, or other secrets.

## Environment configuration

Start from [`.env.example`](.env.example). The backend reads:

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Groq authentication |
| `GROQ_MODEL` | Model used for structured investigation |
| `HINDSIGHT_BASE_URL` | Hindsight service endpoint |
| `HINDSIGHT_API_KEY` | Hindsight authentication |
| `HINDSIGHT_TECHNOVA_BANK_ID` | Server-side TechNova memory bank |
| `HINDSIGHT_CLOUDWORKS_BANK_ID` | Server-side CloudWorks memory bank |
| `DATABASE_PATH` | SQLite database location |
| `BACKEND_HOST`, `BACKEND_PORT` | FastAPI bind configuration |

The Streamlit process uses:

| Variable | Purpose |
|---|---|
| `FRONTEND_BACKEND_URL` | FastAPI base URL |
| `RECALLX_API_MODE` | Frontend mode: `mock` or `real` |
| `RECALLX_SHARED_ACCESS_TOKEN` | Optional shared access token sent as `X-RecallX-Token`; use the same value in the backend and frontend environments. Leave unset to keep local API authentication disabled. |

The backend's `RECALLX_API_MODE` accepts `mock` or `live`. These are process-specific settings: run the backend and frontend in separate terminals. Keep Groq/Hindsight credentials and bank IDs in the backend environment only. The frontend may receive only the optional shared API access token; it must never receive provider credentials or bank IDs. Do not load the root `.env` into the Streamlit process.

## Run RecallX

Run the backend and frontend in separate terminals.

### 1. FastAPI backend

Windows PowerShell:

```powershell
$env:RECALLX_API_MODE = "live"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

macOS / Linux:

```bash
RECALLX_API_MODE=live python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

The backend loads provider credentials from the root `.env`. On startup, it initializes the SQLite schema and registers the approved companies. Initialization is idempotent and does not delete existing incident records.

### 2. Streamlit frontend — live API mode

Windows PowerShell:

```powershell
$env:RECALLX_API_MODE = "real"
$env:FRONTEND_BACKEND_URL = "http://127.0.0.1:8000"
python -m streamlit run frontend/app.py
```

macOS / Linux:

```bash
RECALLX_API_MODE=real FRONTEND_BACKEND_URL=http://127.0.0.1:8000 python -m streamlit run frontend/app.py
```

Open the local Streamlit URL printed in the terminal. The UI should identify the connection as live API mode. Provider calls are made by FastAPI, not by the browser or Streamlit frontend.

### Mock mode

Mock mode lets the frontend run without Groq or Hindsight calls:

```bash
RECALLX_API_MODE=mock streamlit run frontend/app.py
```

Mock mode simulates submission, investigation, company-scoped memory, feedback, and Memory Explorer state in the Streamlit session. It is labelled as mock/demo data. Mock results are not Groq output or actual Hindsight retrieval/retention, and in-memory mock state resets when the session or process is recreated.

## Local development and container deployment

Run both services with the development launcher:

```bash
make dev
```

The launcher starts FastAPI and Streamlit as separate processes. For a containerized setup, first create the two isolated environment files:

```bash
cp .env.backend.example .env.backend
cp .env.frontend.example .env.frontend
```

Put Groq/Hindsight credentials and bank IDs only in `.env.backend`. The frontend file contains only the backend URL, mode, and optional shared access token. Then run:

```bash
docker compose up --build
```

For a fresh, disposable demo database only, set `RECALLX_ENABLE_DEMO_SEED=true` in `.env.frontend`. The Overview page then exposes **Load demo scenario**. It checks that BOTH company workspaces contain no incidents before creating the four synthetic records through the REST API. The fast intake-only action does not call Groq or retain Hindsight memories. Leave the flag false for real workspaces.

The frontend container receives `FRONTEND_BACKEND_URL`, `RECALLX_API_MODE=real`, and optionally `RECALLX_SHARED_ACCESS_TOKEN`. The backend container receives Groq/Hindsight credentials, bank IDs, database path, and the same optional shared token. SQLite data is stored in the named Docker volume.

The investigation-job polling store is process-local; active job IDs are lost if the FastAPI container restarts. SQLite incident and feedback records remain persistent. Use a shared job store before running multiple backend replicas.

## Synthetic demonstration workflow

Canonical fixtures are stored in [`data/demo_incidents/`](data/demo_incidents/):

1. **TechNova first database timeout:** establish a baseline with no relevant prior memory; inspect the connection-pool hypothesis and record the verified successful outcome.
2. **Similar TechNova timeout:** retrieve the first verified incident and compare its evidence with the new incident.
3. **CloudWorks payment HTTP 502:** demonstrate that TechNova's database history is not supplied to CloudWorks; investigate gateway, proxy, deployment, and network hypotheses.
4. **TechNova timeout caused by network connectivity:** record that a pool-oriented recommendation did not resolve this particular incident and preserve the network conditions as context.

Use the seed script only against a resettable demonstration database. It creates records through the public API and repeated runs create additional incidents.

```powershell
$env:RECALLX_API_MODE = "real"
python scripts/seed_demo.py
```

See [`docs/demo_script.md`](docs/demo_script.md) for the judge-facing walkthrough.

## Validation and project status

### Repository integration

The integrated frontend and backend are on the `main` branch. The backend implementation, combined integration, final frontend reconciliation, and subsequent workspace UI fixes were merged through:

- [PR #2 — Backend foundation](https://github.com/pradyxn/RecallX/pull/2)
- [PR #3 — Frontend/backend integration](https://github.com/pradyxn/RecallX/pull/3)
- [PR #4 — Final frontend reconciliation](https://github.com/pradyxn/RecallX/pull/4)
- [PR #8 — Landing scroll and workspace UI](https://github.com/pradyxn/RecallX/pull/8)

### Automated validation

The latest recorded `main` quality workflow completed successfully. The integration PR reports 132 passing automated tests across frontend, backend, and security checks, plus Python compilation and Git whitespace checks. Run the suite locally:

```bash
python -m pytest -q tests
python scripts/run_checks.py
```

### Live integration

The configured Groq and Hindsight services have been connected to the application and the live workflow has been exercised successfully. The live path uses the real FastAPI backend and configured provider services; mock mode is separate and must not be represented as live output.

For a fresh deployment or changed credentials, repeat the live smoke tests: create an incident, investigate with Memory OFF and ON, verify actual Hindsight recall, submit feedback, confirm retention, test both company scopes, and restart the backend to verify SQLite persistence.

### Evaluation

Run the memory evaluation after seeding the real Hindsight banks and starting the backend in live mode:

```powershell
$env:RECALLX_API_MODE = "real"
python scripts/evaluate_memory.py
```

The script runs five retrieval queries, calculates Recall@1 against expected source incidents, performs paired Memory OFF/ON investigations with the same incident inputs, records API latency, and optionally prompts for manual root-cause and time-to-useful-diagnosis review. It does not automatically prove that memory improves accuracy or speed. Report only measured results from the generated `data/memory_evaluation.json`.

Use `--non-interactive` to skip manual prompts; root-cause accuracy and time-to-useful-diagnosis then remain unmeasured.

## Security and operational boundaries

- Never commit provider credentials, `.env`, database files, or secrets.
- Keep Groq/Hindsight credentials and Hindsight bank IDs on the backend only.
- Use synthetic incident data for demos and evaluation.
- Treat model output and retrieved memories as context, not verified truth.
- Require engineer verification before marking a root cause or resolution confirmed.
- RecallX does not execute recommendations or modify production systems.
- Privacy Guard is regex-based and cannot guarantee detection of every secret format.
- Feedback free-text fields are scanned before SQLite persistence and Hindsight retention; a scan failure prevents the save.

## Contributing

Use feature branches and pull requests. Keep the shared API contract stable unless both frontend and backend owners agree to change it. Run the automated checks before opening a PR, and document whether a result came from mock mode, automated tests, or a live provider-backed run.
