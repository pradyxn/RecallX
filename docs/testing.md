# Testing and quality

## Automated project checks

The CI workflow is .github/workflows/quality.yml. It runs on Python 3.11, installs the combined requirements.txt and executes:

~~~bash
python scripts/run_checks.py
~~~

scripts/run_checks.py runs four checks:

1. Python compilation via compileall for frontend, backend/app and scripts.
2. The full test suite via python -m pytest -q tests.
3. Git whitespace comparison against main, origin/main or the documented baseline commit when available.
4. Git whitespace check for the working tree.

Convenience Makefile targets:

~~~bash
make test
make checks
~~~

make test runs pytest directly. make checks runs scripts/run_checks.py.

## Test inventory

The inspected source tree contains 25 test files:

| Area | Test files | Test functions |
|---|---:|---:|
| Backend | 14 | 100 |
| Frontend | 9 | 72 |
| Security | 1 | 14 |
| Evaluation metrics | 1 | 7 |
| **Total** | **25** | **193** |

Two test functions are parameterized: one with three input values and one with five. Expanding those parameters produces 199 pytest cases from the current test sources. This is a source inventory count; the actual run result is reported separately by pytest/CI.

### Backend tests

Cover company listing, health, request schemas, incident creation/retrieval/history, pagination, investigation, feedback validation and persistence, company-bank mapping, Groq response parsing, Hindsight recall/retention and investigation job stages/cancellation.

### Frontend tests

Cover HTTP/mock API adapters, error mapping, no-retry semantics for writes, connection retry behavior for reads, provider-secret boundaries, upload validation, mock demo flow, page routing, landing/navigation contracts, Memory Explorer field usage and PDF export.

### Security tests

Cover email/IP/password/API-key/bearer/private-key redaction, custom patterns, malformed input and fail-closed behavior.

### Evaluation tests

Cover retrieval ranking metrics, graded relevance, duplicate result handling and empty ground truth.

## Local test commands

Activate the virtual environment and run:

~~~bash
python -m pytest -q tests
python scripts/run_checks.py
~~~

A focused test file can be run directly, for example:

~~~bash
python -m pytest -q tests/backend/test_investigation_jobs.py
~~~

## What automated checks do not prove

- The default test suite uses controlled test doubles/fakes and local test databases where appropriate. It does not establish that external Groq or Hindsight credentials work now.
- Mock mode is a simulated application adapter, not a live provider integration check.
- Python compile/test success does not prove every Streamlit control was clicked in a real browser.
- Screenshot capture checks route render headings, browser console/page errors and horizontal overflow. It is not a complete accessibility, contrast or performance audit.
- Provider-backed behavior must be recorded as Live only after it was actually exercised against the configured providers.

## CI status for the inspected main baseline

The quality workflow for main commit 5f9f642 (the code baseline inspected for this documentation update) completed successfully:

[GitHub Actions run](https://github.com/pradyxn/RecallX/actions/runs/50515017012).

The documentation PR triggers the same workflow. Check the PR's current status before treating the documentation revision as CI-verified.

## Memory evaluation

scripts/evaluate_memory.py requires backend RECALLX_API_MODE=live and calls the actual API. It performs five retrieval queries against expected source-incident IDs. It reports Recall@1 plus precision@5, recall@5, MRR@5 and NDCG@5.

Unless --retrieval-only is used, it creates five synthetic evaluation incidents and runs each with Memory OFF and ON. It records API latency independently. In interactive mode it asks the reviewer to assess whether the predicted cause was sufficiently correct and when a useful diagnosis was reached. With --non-interactive, those manual fields remain unmeasured.

The default output is data/memory_evaluation.json. The script posts no feedback, so an evaluation case does not retain its own result as memory before its paired comparison. Only publish results from the actual generated report; do not invent improvements.

Examples:

~~~powershell
$env:RECALLX_API_MODE = "live"
$env:FRONTEND_BACKEND_URL = "http://127.0.0.1:8000"
python scripts/evaluate_memory.py
python scripts/evaluate_memory.py --retrieval-only
python scripts/evaluate_memory.py --non-interactive
~~~

The evaluation uses live API mode. Do not point it at MockAPI and describe the result as a Hindsight measurement.

## Adding tests

- Put backend route/service tests under tests/backend/.
- Put UI/API adapter/page contract tests under tests/frontend/.
- Put redaction tests under tests/security/.
- Put metric tests under tests/evaluation/.
- Prefer deterministic fixtures and injected fake provider clients over network calls.
- Assert privacy boundaries and company isolation as part of relevant tests.
- Run the focused test, then the full suite and run_checks.py.
