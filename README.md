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

The backend-v2 pull request contains a Hindsight client integration using `hindsight-client` (`from hindsight_client import Hindsight`). Before release, verify the pinned SDK version, methods, payload/metadata support, and live retain/recall behavior against the [official Hindsight Python SDK documentation](https://docs.hindsight.ai/cloud/python-sdk/). Do not substitute fabricated or in-memory results while claiming they are Hindsight data.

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

The FastAPI implementation is currently proposed separately in [PR #2](https://github.com/pradyxn/RecallX/pull/2), on `feat/maitreyi-backend-v2`. It is not automatically included in this frontend branch. Review and integrate the backend PR before treating real mode as ready. Once the backend is checked out and configured, start it from the project root:

```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

In another terminal:

```bash
streamlit run frontend/app.py
```

The frontend's `HTTPAPIClient` calls the documented FastAPI routes directly over HTTP. Route names mostly align with the backend-v2 branch, but integration is not yet verified: the company incident-history response and memory-search response have contract discrepancies. See [API contract](contracts/api_contract.md) and [PR #2](https://github.com/pradyxn/RecallX/pull/2). The frontend does not provide a substitute backend in real mode.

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

After Maitreyi's backend is ready, seed via the public API only:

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

Run the owned frontend and security test suite:

```bash
python -m pytest -q tests/frontend tests/security
```

Or run the project check wrapper:

```bash
python scripts/run_checks.py
```

`run_checks.py` compiles the frontend, Privacy Guard, and scripts; runs frontend/security tests; and performs Git whitespace checks. The backend PR reports 41 backend tests, but those tests and live API integration must be run independently on the backend branch and again on the combined integration branch.

## Memory evaluation

After seeding real Hindsight memories and configuring real API mode:

```bash
RECALLX_API_MODE=real python scripts/evaluate_memory.py
```

The script runs five retrieval queries, calculates Recall@1 against expected source incidents, runs paired Memory OFF/ON investigations using the same incident inputs, records API latency, and optionally prompts for manual root-cause and useful-diagnosis review. No feedback is posted during the paired analysis runs, preventing test-incident retention from contaminating its own comparison. Results are written to `data/memory_evaluation.json` and must be interpreted as measurements, not guaranteed improvements.

Use `--non-interactive` to skip manual prompts; in that mode manual root-cause accuracy and time-to-useful-diagnosis remain unmeasured.

## GitHub repository and branch status

The public repository is [`pradyxn/RecallX`](https://github.com/pradyxn/RecallX).

- `main` is the shared baseline branch at `2a592db5781088aee0e9c29c8253ca63aa2b12f2`.
- `feat/pradyun-frontend` contains Pradyun's implementation and is the current working branch.
- The repository's default branch is currently `feat/pradyun-frontend`; use the explicit branch names below when collaborating.
- Review Pradyun's work against `main` through a pull request before merging.
- Maitreyi should create `feat/maitreyi-backend` from the baseline on `main`, not from Pradyun's feature branch.

To refresh both refs locally:

```bash
git fetch origin
git switch feat/pradyun-frontend
git pull --ff-only
git switch main
git pull --ff-only
```

## Git workflow and ownership

- `main` — frozen shared baseline.
- `feat/pradyun-frontend` — Pradyun's frontend, Privacy Guard, security/frontend tests, fixtures, scripts, docs, and README.
- `feat/maitreyi-backend-v2` — current backend implementation proposed in [PR #2](https://github.com/pradyxn/RecallX/pull/2). The older `feat/maitreyi-backend` branch has no common ancestor with `main`; do not use it as the integration source without resolving that history issue.
- `integration/recallx` — integration branch created from updated `main` after both feature branches are reviewed and merged.

Do not independently change the frozen API contract or another participant's owned implementation. Never force-push `main`.

## Known limitations and remaining integration work

- The GitHub repository and both the shared baseline and Pradyun feature branch are now published. The current default branch is still `feat/pradyun-frontend`; the shared baseline is available explicitly as `main`.
- The frontend and backend are proposed in separate open pull requests. PR #2 (`feat/maitreyi-backend-v2`) contains FastAPI routes, database/models/services, Groq integration, Hindsight retrieval/retention, and backend tests. These files are not part of PR #1's frontend branch until the backend PR is reviewed and integrated. Real API integration, contract conformance, and end-to-end company-isolation verification remain pending.
- The frontend has been locally smoke-tested in Streamlit in mock mode, including the Overview and the three workspace routes. This does not verify live FastAPI/Groq/Hindsight behavior.
- GitHub Actions CI is configured in `.github/workflows/quality.yml` for pushes and pull requests. The first run after adding the workflow must complete successfully before treating CI as verified. Run `python scripts/run_checks.py` locally as well.
- Hindsight SDK version and method compatibility must be verified by Maitreyi against the official SDK before backend integration.
- Regex redaction is a basic privacy layer, not a guarantee against every possible secret. Keep backend fail-closed enforcement mandatory.
- Both participants must complete the Band AI Desktop usage required by the project brief and retain genuine evidence; this repository does not establish that usage.
