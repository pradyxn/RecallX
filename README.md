# RecallX — AI Incident Response & Learning Platform

RecallX is a privacy-aware incident-response and learning platform for software engineering teams. It analyzes sanitized incident logs, retrieves relevant engineer-verified historical outcomes from separate company memory banks, recommends investigation steps, and learns from verified feedback.

## Problem and users

Recurring software failures force engineers to repeat investigations and rediscover previous root causes. RecallX gives software engineers, backend developers, DevOps engineers, and SREs a company-scoped record of prior incidents, verified fixes, and context-specific unsuccessful recommendations.

## Features

- Manual incident submission and `.log` / `.txt` upload.
- Backend Privacy Guard for email, IPv4, password, API-key, and configured custom-pattern redaction.
- Structured incident analysis through Groq.
- Hindsight retention and retrieval with separate TechNova and CloudWorks memory banks.
- Historical evidence and relevance explanations.
- Engineer-controlled recommendation outcomes: confirmed success, rejected, attempted failed, modified, and not investigated.
- Memory ON/OFF investigation mode.
- Incident history, Memory Explorer, and measured memory evaluation.

All demonstration incidents are synthetic. RecallX does not connect to production services or perform autonomous remediation.

## Architecture

The system has two independently runnable applications:

- **Frontend:** Python + Streamlit. Owns pages, UI state, API adapter, mock mode, and presentation.
- **Backend:** Python + FastAPI + Pydantic + Uvicorn. Owns API routes, SQLite, Groq, Hindsight, company-bank mapping, incident orchestration, privacy enforcement, and feedback persistence.

The frontend talks to the backend only through the frozen REST contract in [`contracts/api_contract.md`](contracts/api_contract.md). The frontend must not import backend database, Groq, or Hindsight implementation modules.

### Data responsibilities

- **SQLite:** authoritative incident, recommendation, feedback, and verification state. Sanitized incident content only.
- **Hindsight:** persistent learned engineering knowledge and retrieval.
- **Groq:** structured hypotheses and investigation guidance from sanitized content.
- **Privacy Guard:** backend-only enforcement before persistence or external AI/memory calls. A scan failure stops processing.

TechNova (`technova`) and CloudWorks (`cloudworks`) have separate Hindsight banks. Bank IDs are server-side configuration and are never sent by the frontend.

## Technology stack

Python, Streamlit, FastAPI, Pydantic, Uvicorn, Groq API, Hindsight, SQLite, `sqlite3`, regex-based Privacy Guard, pytest, HTTPX, Git, and GitHub.

The merged backend pins the Hindsight Python client to `hindsight-client==1.3.2` (`from hindsight_client import Hindsight`). This version was installed successfully by CI and its documented synchronous `retain` and `recall` methods support the options used here, including metadata, document IDs, synchronous retention, and recall budgets. See the [official SDK guide](https://docs.hindsight.ai/cloud/python-sdk/). Live credentials and server connectivity still require an end-to-end smoke test. Do not substitute fabricated or in-memory results while claiming they are Hindsight data.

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

The Streamlit upload limit is set to 1 MiB in `.streamlit/config.toml` and enforced again by the frontend upload validator. Fill backend-only secrets in `.env`. Never commit `.env`, database files, API keys, or secrets. Only the backend process may load the root `.env`. The Streamlit frontend deliberately does **not** call `load_dotenv`; it reads only `FRONTEND_BACKEND_URL` and `RECALLX_API_MODE` from its own process environment. Do not source the root `.env` into the shell used to launch Streamlit.

## Running the applications

### Mock mode (frontend can run independently)

The default mode is `mock`, so no root `.env` loading is needed by Streamlit. Optionally set only the two frontend variables in the shell:

```bash
export RECALLX_API_MODE=mock
export FRONTEND_BACKEND_URL=http://127.0.0.1:8000
streamlit run frontend/app.py
```

Mock mode simulates submission, analysis, company-scoped memory recall, feedback, and Memory Explorer state in the Streamlit session. Every page labels the results as **DEMO / MOCK DATA**. Mock results are not Groq output or actual Hindsight retrieval/retention. Mock state is in-memory and resets when the session/process is recreated.

### Real API mode

Start the backend in its own terminal so it can load backend secrets from the root `.env`. The backend and frontend use different mode values: the backend accepts `mock` or `live`; the Streamlit frontend accepts `mock` or `real`.

On Windows PowerShell, run the two processes in separate terminals:

```powershell
# Terminal 1 — FastAPI backend
$env:RECALLX_API_MODE = "live"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2 — Streamlit frontend
$env:RECALLX_API_MODE = "real"
$env:FRONTEND_BACKEND_URL = "http://127.0.0.1:8000"
python -m streamlit run frontend/app.py
```

On macOS/Linux, set the same process-specific values with `export`. Do not source or load the root `.env` into the Streamlit process. Keep Groq/Hindsight credentials and bank IDs in the backend process only.

The FastAPI backend and reconciled frontend are merged into `main` through [PR #2](https://github.com/pradyxn/RecallX/pull/2), [PR #3](https://github.com/pradyxn/RecallX/pull/3), and [PR #4](https://github.com/pradyxn/RecallX/pull/4). Passing mock-mode tests is not proof of live Groq or Hindsight operation.

On backend startup, RecallX creates the SQLite schema and registers the two approved companies. This initialization is idempotent and does not delete existing incidents, recommendations, or feedback. A fresh clone does not require a separate database setup command.

## Environment variables

See [`.env.example`](.env.example). Fixed names include:

- `GROQ_API_KEY`, `GROQ_MODEL`
- `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`
- `HINDSIGHT_TECHNOVA_BANK_ID`, `HINDSIGHT_CLOUDWORKS_BANK_ID`
- `DATABASE_PATH`, `BACKEND_HOST`, `BACKEND_PORT`
- `FRONTEND_BACKEND_URL`, `RECALLX_API_MODE`

Groq/Hindsight credentials and bank IDs are backend-only. Never expose them to Streamlit or GitHub.

## Synthetic demonstration workflow

The canonical fixtures are in [`data/demo_incidents/`](data/demo_incidents/):

1. TechNova first database timeout — no prior relevant memory; verify pool exhaustion and record the successful fix.
2. TechNova similar timeout — recall the verified first incident and explain why it is relevant.
3. CloudWorks payment HTTP 502 — investigate gateway/proxy/deployment/network causes without importing TechNova memories.
4. TechNova database timeout with network root cause — record that the pool recommendation was attempted but unsuccessful in this specific context, and verify the network cause.

After configuring Groq and Hindsight credentials and starting the backend in real API mode, seed via the public API only:

```bash
RECALLX_API_MODE=real python scripts/seed_demo.py
```

On PowerShell:

```powershell
$env:RECALLX_API_MODE = "real"
python scripts/seed_demo.py
```

The seed script posts incidents and feedback through the frozen REST API. It does not write directly to SQLite or Hindsight. Run it only against a resettable demo database; repeated runs create additional incident records.

See [`docs/demo_script.md`](docs/demo_script.md) for the judge-facing sequence.

## Tests and checks

Run the complete automated test suite:

```bash
python -m pytest -q tests
```

Or run the project check wrapper:

```bash
python scripts/run_checks.py
```

The check wrapper compiles the frontend, backend and scripts, runs frontend, backend and security tests, and performs Git whitespace checks. A passing automated suite does not replace live Groq/Hindsight verification.

## Memory evaluation

After seeding real Hindsight memories and configuring real API mode:

```bash
RECALLX_API_MODE=real python scripts/evaluate_memory.py
```

The script runs five retrieval queries, calculates Recall@1 against expected source incidents, runs paired Memory OFF/ON investigations using the same incident inputs, records API latency, and optionally prompts for manual root-cause and useful-diagnosis review. No feedback is posted during the paired analysis runs, preventing test-incident retention from contaminating its own comparison. Results are written to `data/memory_evaluation.json` and must be interpreted as measurements, not guaranteed improvements.

Use `--non-interactive` to skip manual prompts; in that mode manual root-cause accuracy and time-to-useful-diagnosis remain unmeasured.

## GitHub repository and branch status

The public repository is [`pradyxn/RecallX`](https://github.com/pradyxn/RecallX). The default branch is `main` and contains the backend plus the reconciled latest frontend. PR #2 (backend), PR #3 (first combined integration), and PR #4 (latest frontend reconciliation) are merged. PR #1 was the earlier frontend-only proposal and is superseded by PR #4.

## Branch ownership

- `main` — shared integrated baseline.
- `feat/pradyun-frontend` — original frontend proposal; its final changes were reconciled through PR #4.
- `feat/maitreyi-backend-v2` — Maitreyi's backend implementation, merged through PR #2.
- `integration/recallx-final` — final integration branch, merged into `main` through PR #4 and retained as the integration record.

The older `feat/maitreyi-backend` branch has unrelated history and is not an integration source. Do not force-push `main`, delete the original feature branches or overwrite backend-owned files to resolve frontend conflicts.

## Known limitations and remaining integration work

- PR #3 documented an HTTP 502 during live AI investigation. The code is integrated, but the live cause cannot be confirmed without valid backend Groq credentials and a running service.
- Live Groq investigation, Hindsight retain/recall, company-bank isolation, and restart persistence remain release smoke tests. Do not claim live end-to-end readiness until they pass.
- `hindsight-client==1.3.2` is pinned. The CI environment installed it successfully and the automated test suite passed; the live Hindsight server and bank IDs still require configuration.
- The merged `main` quality run passed: 132 tests, Python compilation, and both whitespace checks. This does not establish live provider connectivity.
- Regex redaction is a basic privacy layer and does not guarantee detection of every possible secret. Keep backend fail-closed enforcement mandatory, review request-size limits and logs, and use synthetic data for demonstrations.
- Both participants must complete any platform-usage requirements specified in the project brief and retain genuine evidence. This repository alone does not establish that usage.
