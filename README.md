# RecallX

**Engineer-led incident response with persistent, company-scoped engineering memory.**

[![Quality checks](https://github.com/pradyxn/RecallX/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/pradyxn/RecallX/actions/workflows/quality.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![License not specified](https://img.shields.io/badge/license-not%20specified-lightgrey)

> Documentation for the integrated main branch. No LICENSE file is present in the inspected repository; see [License](#license).

## Table of contents

- [Screenshots and demo](#screenshots-and-demo)
- [What is RecallX](#what-is-recallx)
- [The problem](#the-problem)
- [How RecallX solves it](#how-recallx-solves-it)
- [Key features](#key-features)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Quick start: mock mode](#quick-start-mock-mode)
- [Live setup](#live-setup)
- [Configuration](#configuration)
- [Usage walkthrough](#usage-walkthrough)
- [API reference](#api-reference)
- [Testing and quality](#testing-and-quality)
- [Memory evaluation](#memory-evaluation)
- [Security and privacy](#security-and-privacy)
- [Known limitations and roadmap](#known-limitations-and-roadmap)
- [Troubleshooting and FAQ](#troubleshooting-and-faq)
- [Hackathon context](#hackathon-context)
- [Team and credits](#team-and-credits)
- [Contributing](#contributing)
- [License](#license)

## Screenshots and demo

Screenshots were not generated in this documentation environment: the repository could be inspected through GitHub, but a local clone could not be created because outbound DNS/network access was unavailable.

**Screenshot TODOs — capture these from the running application and add them under docs/assets/:**

| Intended image | Exact path | Capture |
|---|---|---|
| Landing page | docs/assets/landing-home.png | Full home page with particle background |
| Operations overview | docs/assets/workspace-overview.png | Metrics, attention queue and history |
| Incident intake | docs/assets/incident-intake.png | Paste/upload controls and similar-incident panel |
| AI investigation | docs/assets/ai-investigation.png | Hypotheses, progress and feedback |
| Memory Explorer | docs/assets/memory-explorer.png | Company-scoped history and memory search |

The capture procedure is in [Visual capture and responsive audit](docs/frontend.md#visual-capture-and-responsive-audit). The helper script writes generated captures to docs/screens/after/; copy reviewed images to the paths above before embedding them here.

**Demo video TODO:** add the public demo URL when one is available. The four synthetic fixtures and presenter sequence are documented in [the demo script](docs/demo_script.md).

## What is RecallX

RecallX is an AI-assisted incident-response application that helps engineers investigate software incidents and reuse relevant lessons from earlier work. A Streamlit frontend sends requests to a FastAPI backend, which sanitizes incident evidence, stores application records in SQLite, calls Groq for structured analysis, and uses Hindsight for persistent memory retrieval and retention. Engineers review hypotheses and record the outcomes they actually observed. RecallX is decision support: it does not execute remediation or confirm a root cause on an engineer's behalf.

## The problem

Incident response often repeats work. Logs, service context, previous investigations and the reasons a proposed fix succeeded or failed can be scattered across tickets or individual notes. A new incident may therefore be investigated without context that an engineer already established.

A memory-enabled assistant also introduces a separate risk: an old recommendation can look authoritative when its conditions no longer apply. A useful system must retain context about the outcome, not turn every historical suggestion into a universal rule.

## How RecallX solves it

1. An engineer submits a service incident and supporting logs.
2. The backend redacts supported sensitive patterns before persisting or forwarding evidence.
3. Groq returns structured categories, severity, hypotheses, log evidence, investigation steps and recommendations.
4. When Memory is ON, Hindsight retrieves relevant context from the selected company's memory bank.
5. The engineer verifies the evidence and records one of five recommendation outcomes.
6. SQLite remains the authoritative application record. Eligible, sanitized feedback is retained in Hindsight for future recall.

**SQLite is the source of truth; Hindsight is the memory and retrieval layer.**

## Key features

### Incident intake and privacy

- Paste logs or upload .log / .txt files.
- Upload validation enforces UTF-8 text and a maximum of **1,000,000 bytes**; empty, binary and unsupported files are rejected.
- Backend Privacy Guard redacts email addresses, valid IPv4 addresses, password assignments, recognized API/token patterns, PEM private-key blocks and configured custom regex patterns.
- Privacy scanning is fail-closed: a scan error prevents incident or feedback persistence and provider calls.

### Investigation and learning

- Groq produces structured hypotheses, severity, evidence, investigation steps and recommendations.
- Hindsight recall is scoped to TechNova or CloudWorks and can be explicitly enabled or disabled.
- Five feedback outcomes: confirmed_success, rejected, attempted_failed, modified and not_investigated.
- Paired Memory ON/OFF comparison for the selected incident; this is an observation, not proof of improved accuracy.
- Background investigation jobs expose progress stages and cooperative cancellation; the synchronous endpoint remains supported.

### Operational workspaces and exports

- Overview dashboard with company-scoped incident history, filters, status summaries and an attention queue.
- Memory Explorer with paginated incident history, incident details and Hindsight search.
- Postmortem export from the investigation view as Markdown and PDF.
- Optional one-click intake-only seeding of four synthetic scenarios, guarded by an explicit opt-in and empty-company check.

### Development and interface

- Clearly labelled mock mode simulates the UI workflow without Groq or Hindsight calls.
- Landing page includes an interactive learning-loop sequence, scroll reveals, pointer-reactive cards and a particle field. Reduced-motion preferences are respected.
- Shared navigation and company selector preserve workspace context in the URL.

## How it works

**Submit → sanitize → investigate → engineer verification → retain → recall**

~~~mermaid
flowchart TD
    A["Engineer submits incident"] --> B["FastAPI validates request"]
    B --> C["Privacy Guard redacts evidence"]
    C --> D["SQLite stores sanitized incident"]
    D --> E{"Memory enabled?"}
    E -- "Yes" --> F["Hindsight recalls selected company history"]
    E -- "No" --> G["No historical context"]
    F --> H["Groq generates structured analysis"]
    G --> H
    H --> I["SQLite stores analysis and recommendations"]
    I --> J["Engineer verifies evidence and outcome"]
    J --> K["Privacy Guard sanitizes feedback"]
    K --> L["SQLite stores feedback"]
    L --> M{"Eligible for retention?"}
    M -- "Yes" --> N["Hindsight retains contextual lesson"]
    M -- "No" --> O["No failure memory is created"]
    N --> P["Future incident can recall company-scoped lesson"]
    O --> P
~~~

The five learning-loop stages displayed on Home are **Incident submitted**, **AI investigation**, **Engineer verification**, **Memory retained** and **Future recall**. A memory is not proof that a new incident has the same cause.

## Architecture

~~~mermaid
flowchart LR
    U["Engineer"] --> UI["Streamlit frontend"]
    UI -->|"REST /api/v1"| API["FastAPI backend"]
    API --> PG["Privacy Guard"]
    PG --> DB[("SQLite")]
    API --> GROQ["Groq"]
    API --> HM["Hindsight"]
    DB --> API
    HM --> API
    GROQ --> API
    API --> UI
~~~

| Component | Responsibility |
|---|---|
| Streamlit frontend | Pages, navigation, session state, uploads, API adapter, presentation and mock mode |
| FastAPI backend | Request validation, access-token middleware, orchestration, routes and service boundaries |
| Privacy Guard | Backend redaction of supported patterns; scanning fails closed |
| Groq | Structured investigation from sanitized evidence and optional recalled context |
| SQLite | Authoritative companies, incidents, recommendations, feedback and verification state |
| Hindsight | Persistent semantic memory and retrieval of eligible company-scoped lessons |

The frontend calls FastAPI over HTTP. It must not import backend implementation modules or receive Groq/Hindsight credentials or raw Hindsight bank IDs. The backend maps the approved company ID to its configured Hindsight bank.

See [Architecture](docs/architecture.md), [Frontend guide](docs/frontend.md) and [Backend guide](docs/backend.md).

## Technology stack

Version ranges below are from the root combined requirements file used by CI. Split container requirement files have some looser minimum ranges.

| Area | Package / service | Declared version |
|---|---|---|
| Runtime | Python | 3.11 in CI and Docker; use 3.11+ |
| Frontend | Streamlit | >=1.52,<2.0 |
| HTTP client | HTTPX | >=0.27,<1.0 |
| API | FastAPI | >=0.115,<1.0 |
| ASGI server | Uvicorn | >=0.30,<1.0 |
| Validation | Pydantic | >=2.8,<3.0 |
| Upload parsing | python-multipart | >=0.0.9,<1.0 |
| Environment | python-dotenv | >=1.0,<2.0 |
| Investigation model | Groq Python SDK | >=0.18,<2.0 |
| Persistent memory | hindsight-client | ==1.3.2 |
| Tests | pytest | >=8.3,<10.0 |
| Browser capture | Playwright | >=1.50,<2.0 |
| Application records | SQLite | Python standard-library sqlite3 |
| Memory service | Hindsight | External service; configure URL, API key and company bank IDs |

## Project structure

The following tree is based on the current repository tree. Repetitive __init__.py and .gitkeep files are omitted where they add no navigational value.

~~~text
RecallX/
├── .github/workflows/quality.yml     # CI quality workflow
├── .streamlit/config.toml            # Streamlit theme and upload limit
├── .env.example                      # Combined local environment example
├── .env.backend.example              # Backend-only environment example
├── .env.frontend.example             # Provider-secret-free frontend example
├── Dockerfile                        # FastAPI container
├── frontend/Dockerfile               # Streamlit container
├── docker-compose.yml                # Services and persistent data volume
├── Makefile                          # dev, test and checks targets
├── requirements*.txt                 # Combined and split dependencies
├── backend/app/
│   ├── api/routes/                   # Companies, incidents, jobs and memories
│   ├── core/config.py                # Backend environment configuration
│   ├── db/                           # SQLite connections and schema
│   ├── models/domain.py              # Domain records and enums
│   ├── schemas/api.py                # Pydantic schemas
│   ├── security/privacy_guard.py     # Fail-closed regex redaction
│   └── services/                     # Incident, Groq and Hindsight services
├── frontend/
│   ├── app.py                        # Home renderer and route bridge
│   ├── assets/                       # HTML, CSS and JavaScript effects
│   ├── components/                   # Theme, navigation, presentation and exports
│   ├── pages/                        # Overview, Submit, Investigation and Memory
│   └── services/                     # API adapters and upload validation
├── contracts/
│   ├── api_contract.md               # Shared REST contract
│   └── examples/                     # Canonical JSON examples
├── data/demo_incidents/              # Four synthetic fixtures and manifest
├── docs/                             # Setup, architecture, API and operations guides
├── scripts/                          # Dev, seed, evaluation, checks and screenshots
└── tests/
    ├── backend/                      # API routes, services and jobs
    ├── evaluation/                   # Retrieval metric tests
    ├── frontend/                     # UI contracts, adapters, mock mode and validation
    └── security/                     # Privacy Guard tests
~~~

## Quick start: mock mode

Mock mode is the quickest way to explore the UI. It does not require Groq credentials, a Hindsight service or a running FastAPI process. Mock outputs are synthetic and must not be described as provider-backed results.

### 1. Clone and install

**Windows PowerShell**

~~~powershell
git clone https://github.com/pradyxn/RecallX.git
cd RecallX
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
~~~

**macOS / Linux**

~~~bash
git clone https://github.com/pradyxn/RecallX.git
cd RecallX
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
~~~

### 2. Start Streamlit in mock mode

**Windows PowerShell**

~~~powershell
$env:RECALLX_API_MODE = "mock"
python -m streamlit run frontend/app.py
~~~

**macOS / Linux**

~~~bash
RECALLX_API_MODE=mock python -m streamlit run frontend/app.py
~~~

### 3. Open the app

Open the URL printed by Streamlit, normally http://localhost:8501. The shared header should show **Mock data**. Explore Home, Overview, Submit, Investigate and Memory. Mock data is held in Streamlit process/session state and resets when that state is recreated.

## Live setup

Live mode uses both processes. The backend mode is live; the Streamlit frontend mode is real. These values are intentionally different.

### Configure provider services

Create a root .env from .env.example for direct local backend startup, or use isolated .env.backend and .env.frontend files with scripts/dev.py or Docker Compose.

Set these backend values:

- GROQ_API_KEY — required when backend mode is live.
- GROQ_MODEL — defaults to openai/gpt-oss-120b.
- HINDSIGHT_BASE_URL and HINDSIGHT_API_KEY.
- HINDSIGHT_TECHNOVA_BANK_ID and HINDSIGHT_CLOUDWORKS_BANK_ID.
- DATABASE_PATH — defaults to ./data/recallx.db.

Hindsight values may be left unconfigured during startup, but Hindsight retrieval/retention will not be available. The backend logs a warning and investigations can continue without recalled memory. Provider credentials and raw bank IDs must remain backend-only.

### Start both services with the development launcher

scripts/dev.py loads .env.backend (falling back to root .env) for the backend. It loads only an allowlist of frontend settings from .env.frontend and strips provider-prefixed variables before starting Streamlit.

~~~bash
python scripts/dev.py
~~~

The same command works in PowerShell after activating the virtual environment. Open http://127.0.0.1:8501; check backend readiness at http://127.0.0.1:8000/healthz.

### Start services manually

Backend terminal:

~~~powershell
$env:RECALLX_API_MODE = "live"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
~~~

Frontend terminal:

~~~powershell
$env:RECALLX_API_MODE = "real"
$env:FRONTEND_BACKEND_URL = "http://127.0.0.1:8000"
python -m streamlit run frontend/app.py
~~~

On macOS/Linux, prefix the backend command with RECALLX_API_MODE=live and the frontend command with RECALLX_API_MODE=real FRONTEND_BACKEND_URL=http://127.0.0.1:8000.

### Make targets

| Command | Action |
|---|---|
| make dev | Runs python scripts/dev.py and starts both live services |
| make test | Runs python -m pytest -q tests |
| make checks | Runs python scripts/run_checks.py |

Use GNU Make on Windows if you want to use these targets from PowerShell.

### Docker Compose

~~~bash
cp .env.backend.example .env.backend
cp .env.frontend.example .env.frontend
docker compose up --build
~~~

Keep provider credentials and Hindsight bank IDs only in .env.backend. Leave the frontend file provider-secret-free. Open http://localhost:8501; the API is exposed at http://localhost:8000. Docker Compose stores SQLite data in the named recallx-data volume. See [Deployment](docs/deployment.md).

## Configuration

| Variable | Process | Required | Default |
|---|---|---:|---|
| RECALLX_API_MODE | Backend | No | mock (mock or live) |
| GROQ_API_KEY | Backend | Live mode | None |
| GROQ_MODEL | Backend | No | openai/gpt-oss-120b |
| HINDSIGHT_BASE_URL | Backend | For Hindsight | None |
| HINDSIGHT_API_KEY | Backend | For Hindsight | None |
| HINDSIGHT_TECHNOVA_BANK_ID | Backend | For TechNova memory | None |
| HINDSIGHT_CLOUDWORKS_BANK_ID | Backend | For CloudWorks memory | None |
| DATABASE_PATH | Backend | No | ./data/recallx.db |
| BACKEND_HOST | Backend | No | 127.0.0.1 |
| BACKEND_PORT | Backend | No | 8000 |
| FRONTEND_BACKEND_URL | Frontend | Live mode | http://127.0.0.1:8000 |
| RECALLX_SHARED_ACCESS_TOKEN | Backend and frontend | No | Disabled when empty |
| RECALLX_ENABLE_DEMO_SEED | Frontend / seed script | No | false |

The processes use different mode values: backend mock/live, frontend mock/real. The optional shared token must match in both environments and is sent as X-RecallX-Token; it protects /api/* routes but not /healthz. Hindsight bank IDs are selected by the backend from the approved company ID and are never supplied by the browser.

See the full [Configuration reference](docs/configuration.md).

## Usage walkthrough

1. **Home:** review the product flow. The five-step learning loop is interactive; its buttons change the explanatory stage.
2. **Overview:** select TechNova or CloudWorks, review incident totals, unresolved/high-priority records and filtered history. Investigate a record from the attention queue or history.
3. **Submit:** select a company, enter incident title/service/environment, paste logs or upload a UTF-8 .log / .txt file, then submit. **Find similar past incidents** searches only the selected company's Hindsight scope.
4. **Investigate:** choose an incident, turn historical memory ON or OFF, start the investigation, inspect progress and review hypotheses with their log evidence. Record the outcome an engineer actually observed.
5. **Memory:** filter incident history, inspect details and search persistent Hindsight memory within the selected company.

### Canonical synthetic scenarios

The manifest at data/demo_incidents/manifest.json defines four synthetic examples. The production-simulated environment label is intentional; these are not production logs.

| Fixture | Company / service | Expected cause in the fixture manifest |
|---|---|---|
| 01_technova_first_database_timeout.log | TechNova / order-service | Database connection-pool exhaustion |
| 02_technova_similar_database_timeout.log | TechNova / order-service | Database connection-pool exhaustion |
| 03_cloudworks_payment_gateway_502.log | CloudWorks / payment-api | Payment gateway upstream failure |
| 04_technova_network_root_cause.log | TechNova / order-service | Network connectivity interruption between application and database subnets |

The optional Overview button invokes scripts/seed_demo.py --intake-only: it creates incident records only. It does not run AI investigations or retain memories. The full script can submit investigations and synthetic feedback; it requires an explicitly enabled seed flag, live mode and both company workspaces to be empty. Read [Demo script](docs/demo_script.md) first.

## API reference

The API prefix is /api/v1. When RECALLX_SHARED_ACCESS_TOKEN is set, every /api/* request must include X-RecallX-Token. GET /healthz is outside that middleware check.

| Method | Path | Purpose | Auth |
|---|---|---|---|
| GET | /healthz | Database and provider configuration status | Public |
| GET | /api/v1/companies | List approved workspaces | Optional shared token |
| POST | /api/v1/incidents | Validate, sanitize and create an incident | Optional shared token |
| GET | /api/v1/incidents/{incident_id} | Retrieve incident, analysis, recommendations and feedback | Optional shared token |
| GET | /api/v1/companies/{company_id}/incidents | Filtered and paginated company history | Optional shared token |
| POST | /api/v1/incidents/{incident_id}/investigate | Synchronous investigation | Optional shared token |
| POST | /api/v1/incidents/{incident_id}/investigate/jobs | Queue a background investigation | Optional shared token |
| GET | /api/v1/investigations/{job_id} | Poll job state and progress | Optional shared token |
| POST | /api/v1/investigations/{job_id}/cancel | Request cooperative cancellation | Optional shared token |
| POST | /api/v1/incidents/{incident_id}/feedback | Save engineer outcome and attempt eligible retention | Optional shared token |
| GET | /api/v1/memories/search | Search Hindsight within an approved company scope | Optional shared token |

See [API guide](docs/api.md) and the [canonical API contract](contracts/api_contract.md).

~~~bash
curl -X POST http://127.0.0.1:8000/api/v1/incidents -H "Content-Type: application/json" -d '{"company_id":"technova","title":"Database timeout","service_name":"order-service","environment":"production-simulated","source_type":"manual","content":"ERROR connection timeout"}'
curl -X POST http://127.0.0.1:8000/api/v1/incidents/INCIDENT_UUID/investigate -H "Content-Type: application/json" -d '{"memory_enabled":true}'
curl -X POST http://127.0.0.1:8000/api/v1/incidents/INCIDENT_UUID/feedback -H "Content-Type: application/json" -d '{"outcome":"attempted_failed","reason":"The attempted check did not resolve the synthetic incident."}'
curl -G http://127.0.0.1:8000/api/v1/memories/search --data-urlencode "company_id=technova" --data-urlencode "q=database timeout" --data-urlencode "limit=5"
~~~


## Testing and quality

CI runs on Python 3.11. It installs requirements.txt and runs python scripts/run_checks.py, which performs Python compilation, the full pytest suite and Git whitespace checks.

The current tree contains **25 test files** and **193 test functions**. Two test functions are parametrized (3 + 5 input values), giving **199 pytest cases** when expanded. The most recent recorded main-branch quality run for the inspected code baseline, commit 5f9f642, completed successfully. This documentation update has its own PR check; see its PR checks before treating that revision as verified.

~~~bash
python -m pytest -q tests
python scripts/run_checks.py
~~~

These checks do not call live Groq or Hindsight providers. Mock mode is a simulated application path; automated tests verify code contracts and mocked service behavior; a live provider check requires real credentials and service access. See [Testing](docs/testing.md).

## Memory evaluation

scripts/evaluate_memory.py requires backend RECALLX_API_MODE=live and calls the real FastAPI/Hindsight path. It runs five retrieval queries, calculates Recall@1 and top-five precision, recall, MRR and NDCG, then runs five synthetic analysis cases with Memory OFF and ON unless --retrieval-only is supplied. API latency is recorded separately. Interactive mode asks a reviewer to judge root-cause usefulness and time-to-useful-diagnosis; --non-interactive leaves those manual measures unset.

The default output is data/memory_evaluation.json. Do not publish an improvement percentage unless it is present in a completed measurement report and the evaluation setup is described. See [Memory evaluation](docs/testing.md#memory-evaluation).

## Security and privacy

- Backend Privacy Guard redacts emails, valid IPv4 addresses, password assignments, selected API-key/token patterns, PEM private-key blocks and caller-configured custom regex patterns.
- A scanner initialization or sanitization failure stops incident/feedback persistence and avoids forwarding unsanitized input to Groq or Hindsight.
- The optional shared token is checked with constant-time comparison on /api/* paths. It is disabled when unset.
- Groq/Hindsight credentials and Hindsight bank IDs belong only to the backend environment.
- Incident evidence and engineer feedback are untrusted input. Model output and retrieved memories are context, not verified truth.
- The system does not execute commands, deploy changes or perform autonomous remediation.
- Regex redaction is not DLP and cannot guarantee discovery of every secret format. Use synthetic data for demos and avoid entering production secrets.

Read [SECURITY.md](SECURITY.md) and [Backend guide](docs/backend.md#privacy-guard).

## Known limitations and roadmap

### Current limitations

- Investigation jobs live in a process-local dictionary and thread pool. A backend restart clears job polling state; multiple backend replicas need a shared job store.
- The job worker uses four worker threads and currently limits active jobs to eight. Completed records are pruned to a bounded in-memory history.
- SQLite is a single-node application database. It uses WAL and bounded lock waits, but it is not a shared multi-writer database for horizontally scaled API replicas.
- Privacy Guard is regex-based and only detects patterns it knows about.
- Hindsight may be absent or unreachable. Investigations can proceed without recalled memories when that integration is unavailable; verify response warnings rather than assuming memory was used.
- Browser screenshots, keyboard/accessibility review and production load profiling require an actual local/browser environment; source checks do not replace them.

### Ideas, not implemented guarantees

- Shared durable job storage for multi-replica deployment.
- Centralized secret detection or organization-wide policy management.
- Broader browser-level interaction and accessibility automation.
- Operational metrics for retention quality and human-reviewed diagnosis outcomes.

See [Deployment](docs/deployment.md) and [Visual fix report](docs/visual_fix_report.md).

## Troubleshooting and FAQ

| Symptom | Check |
|---|---|
| Port 8000 or 8501 is already in use | Stop the existing process or choose another backend port and point FRONTEND_BACKEND_URL to it. Streamlit's port can be set with --server.port. |
| Frontend shows Mock data | Set frontend RECALLX_API_MODE=real and its backend URL; keep backend RECALLX_API_MODE=live. |
| Backend refuses to start because Groq is missing | Set GROQ_API_KEY in the backend environment. Startup in live mode requires it. |
| Investigation runs without memory | Check Hindsight base URL, API key and both bank IDs in backend configuration; then inspect /healthz and API warnings. Configured does not prove reachability. |
| API returns 401 | If token auth is enabled, ensure backend and frontend use the same RECALLX_SHARED_ACCESS_TOKEN. |
| Docker data appears reset | Confirm recallx-data is mounted. Avoid docker compose down -v unless you intend to delete persisted data. |
| PowerShell blocks venv activation | For the current terminal only, run Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass, then activate again. |
| Hindsight or Groq rate-limits a request | Check provider quota/rate limits. Retry later or use valid provider configuration; repeated button clicks do not increase quota. |

More diagnostics: [Getting started](docs/getting-started.md#troubleshooting) and [Deployment](docs/deployment.md#troubleshooting).

## Hackathon context

RecallX was built for **Hack With Hyderabad 4.0**, under the Hindsight memory-agent theme. Hindsight is a persistent memory layer: RecallX retains sanitized incident context with engineer-recorded outcomes, then recalls relevant records inside the selected company's scope during a later investigation. SQLite remains the authoritative incident/feedback store; Hindsight is not the application's transactional database.

Event: [Hack With Hyderabad 4.0 — Devnovate](https://devnovate.co/event/hack-with-hyderabad-40/team-formation).

## Team and credits

- **Pradyun Marukala — frontend:** [GitHub](https://github.com/pradyxn).
- **Maitreyi — backend:** backend architecture, API and provider integration. [GitHub](https://github.com/maitreyi0622).

Credits: [Hindsight](https://github.com/vectorize-io/hindsight), [Groq](https://groq.com/), [Streamlit](https://streamlit.io/) and [FastAPI](https://fastapi.tiangolo.com/).

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a change. Use a topic branch, preserve the shared API contract, label mock/test/live evidence accurately and run the repository checks.

## License

**TODO — maintainer decision required.** No LICENSE file exists in the inspected repository, and no license has been selected in this task. Do not assume the code is MIT, Apache-2.0 or otherwise open-source licensed. Add a license file only after the repository owner chooses the terms.
