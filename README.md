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

Start the backend in its own terminal so it can load backend secrets from `.env`. In a separate frontend terminal, set only the public backend URL and mode:

```bash
export RECALLX_API_MODE=real
export FRONTEND_BACKEND_URL=http://127.0.0.1:8000
```

On PowerShell, use `$env:RECALLX_API_MODE = "real"` and `$env:FRONTEND_BACKEND_URL = "http://127.0.0.1:8000"`. Do not source or load the root `.env` into the Streamlit process.

The FastAPI backend and the first combined application integration are already merged into `main` through [PR #2](https://github.com/pradyxn/RecallX/pull/2) and [PR #3](https://github.com/pradyxn/RecallX/pull/3). The latest frontend reconciliation is being staged separately; mock-mode success is not proof of live Groq or Hindsight operation.

Start the backend from the repository root:

```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

In another terminal, run Streamlit with `RECALLX_API_MODE=real` and `FRONTEND_BACKEND_URL=http://127.0.0.1:8000`. Keep provider credentials and Hindsight bank IDs in the backend process only.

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

The public repository is [`pradyxn/RecallX`](https://github.com/pradyxn/RecallX). The default branch is `main` and already contains the backend implementation and first combined frontend/backend integration. PR #1 (latest frontend) remains open with conflicts; PR #2 (backend) and PR #3 (initial integration) are merged. The latest frontend reconciliation is being prepared on `integration/recallx-final` from current `main`.

## Branch ownership

- `main` — shared integrated baseline.
- `feat/pradyun-frontend` — latest frontend presentation, navigation, API adapter and frontend tests.
- `feat/maitreyi-backend-v2` — Maitreyi's backend implementation, already merged.
- `integration/recallx-final` — staging branch for reconciling the latest frontend with the integrated application.

The older `feat/maitreyi-backend` branch has unrelated history and is not an integration source. Do not force-push `main`, delete the original feature branches or overwrite backend-owned files to resolve frontend conflicts.

## Known limitations and remaining integration work

- PR #3's integration description reported that live AI investigation was returning HTTP 502. The cause and current status must be established with real credentials and a running backend.
- Live Groq analysis, Hindsight retain/recall, company-bank isolation, and restart persistence must be tested against the configured services before claiming end-to-end readiness.
- The exact installed `hindsight-client` version and its live API compatibility need verification; the dependency is not yet pinned.
- Regex redaction is a basic privacy layer and does not guarantee detection of every possible secret. Keep backend fail-closed enforcement mandatory, review request-size limits and logs, and use synthetic data for demonstrations.
- Run the full backend-inclusive CI suite on the final integration branch. Mock tests and earlier CI runs do not prove live AI or memory behavior.
- Both participants must complete any platform-usage requirements specified in the project brief and retain genuine evidence. This repository alone does not establish that usage.
