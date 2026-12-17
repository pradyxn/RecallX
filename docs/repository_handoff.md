# RecallX Repository Handoff

## Repository and current state

Repository: [`pradyxn/RecallX`](https://github.com/pradyxn/RecallX)  
Default branch: `main`

The frontend and backend are integrated in `main`. The final frontend reconciliation and subsequent workspace UI fixes are merged. The live Groq and Hindsight configuration is connected, and the application workflow has been exercised successfully.

Relevant merged pull requests:

- [PR #2 — Backend foundation](https://github.com/pradyxn/RecallX/pull/2)
- [PR #3 — Frontend/backend integration](https://github.com/pradyxn/RecallX/pull/3)
- [PR #4 — Final frontend reconciliation](https://github.com/pradyxn/RecallX/pull/4)
- [PR #8 — Landing scroll and workspace UI](https://github.com/pradyxn/RecallX/pull/8)

PR #1 was an earlier frontend-only proposal and is superseded by the reconciled integration. The feature and integration branches remain as historical development branches; `main` is the shared baseline.

## Product overview

RecallX is an AI-assisted incident response and engineering-memory application. Engineers submit incident descriptions or log files, receive structured investigation guidance from Groq, retrieve company-scoped historical context from Hindsight, and record what happened after trying a recommendation.

RecallX is decision support, not autonomous remediation. AI-generated causes remain hypotheses until an engineer verifies them.

## Architecture

- **Streamlit frontend:** landing and workspace UI, incident submission, AI Investigation, Memory Explorer, API adapter, upload validation, and mock mode.
- **FastAPI backend:** REST endpoints, request validation, incident orchestration, company selection, provider integrations, privacy enforcement, and persistence.
- **Privacy Guard:** backend regex-based redaction with fail-closed behavior for scanner failures.
- **Groq:** structured incident analysis and investigation recommendations.
- **Hindsight:** persistent semantic memory and retrieval of previous engineering outcomes.
- **SQLite:** authoritative incident, recommendation, feedback, and verification records.

The frontend communicates through the frozen REST contract at [`contracts/api_contract.md`](../contracts/api_contract.md). Provider credentials and Hindsight bank IDs are backend-only.

## Company memory boundaries

The two configured company scopes are:

- `technova` — TechNova, online order handling.
- `cloudworks` — CloudWorks, cloud services, APIs, and infrastructure.

The frontend sends the approved company ID. The backend resolves it to the configured Hindsight bank. A client must never supply a raw bank ID.

## Runtime configuration

See the root [`.env.example`](../.env.example). The backend requires Groq and Hindsight configuration:

- `GROQ_API_KEY`, `GROQ_MODEL`
- `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`
- `HINDSIGHT_TECHNOVA_BANK_ID`, `HINDSIGHT_CLOUDWORKS_BANK_ID`

The backend process uses `RECALLX_API_MODE=live`. The Streamlit process uses `RECALLX_API_MODE=real` and `FRONTEND_BACKEND_URL`. These are different process-level mode values. Do not load the root `.env` into the Streamlit process.

Start the backend:

```bash
RECALLX_API_MODE=live python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Start the frontend in a second terminal:

```bash
RECALLX_API_MODE=real FRONTEND_BACKEND_URL=http://127.0.0.1:8000 python -m streamlit run frontend/app.py
```

For Windows PowerShell, set the environment variables with `$env:NAME = "value"` before running each command.

## Live integration status

The project owner has confirmed that the configured API credentials and environment are connected and that the live application workflow works. This is separate from mock-mode testing.

For a new environment or after changing provider credentials, repeat these checks:

1. Submit a synthetic incident through Streamlit.
2. Investigate with Memory OFF and verify that no memories are returned or injected.
3. Investigate a related incident with Memory ON and verify actual Hindsight recall.
4. Submit engineer feedback and confirm its retention status.
5. Search memories under TechNova and CloudWorks separately.
6. Restart the backend and verify SQLite records persist.

Do not report a live check as passed unless it was actually exercised against configured services.

## Automated validation

The latest recorded `main` quality workflow completed successfully. The final integration PR reports 132 passing tests across frontend, backend, and security checks, along with Python compilation and Git whitespace checks.

Run locally:

```bash
python -m pytest -q tests
python scripts/run_checks.py
```

Automated tests and CI do not replace provider-backed smoke tests.

## Security limitations and outstanding work

- Privacy Guard detects supported email, IPv4, password, API-key/bearer-token, and configured custom-regex patterns. It is regex-based and cannot guarantee detection of every secret.
- Incident content is scanned before persistence and external AI/memory calls.
- **Outstanding:** feedback free-text fields (`reason`, `confirmed_root_cause`, `resolution`, and `modified_recommendation`) are included in Hindsight retention without a second Privacy Guard pass. Implement sanitization and regression tests before using real sensitive feedback.
- Do not place credentials, tokens, personal data, or production secrets in synthetic incident or feedback content.
- Treat AI analysis and recalled memories as context; require engineer verification.
- No autonomous remediation or production-system changes are performed.

## Ownership and change coordination

The work was developed collaboratively. The Streamlit frontend, Privacy Guard, demo fixtures, evaluation tooling, and much of the documentation were contributed by Pradyun. The FastAPI backend, database layer, domain models, Groq engine, and Hindsight service were contributed by Maitreyi.

The REST contract is the shared interface. Coordinate changes to request/response schemas before merging changes that affect both applications.

## Demo and evaluation

- Judge walkthrough: [`docs/demo_script.md`](demo_script.md)
- Synthetic fixtures: [`data/demo_incidents/`](../data/demo_incidents/)
- Evaluation: `scripts/evaluate_memory.py`
- API contract: [`contracts/api_contract.md`](../contracts/api_contract.md)

Use synthetic data, distinguish mock output from live provider output, and report only measured evaluation results.
