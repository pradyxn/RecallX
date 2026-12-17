# RecallX Repository Handoff

## Current GitHub state

Repository: [`pradyxn/RecallX`](https://github.com/pradyxn/RecallX)

- `main` is the shared baseline and contains the backend implementation plus the first combined integration (PR #3).
- PR #1 (`feat/pradyun-frontend`) remains open and reports merge conflicts against current `main`.
- PR #2 (`feat/maitreyi-backend-v2`) is merged.
- PR #3 (`integration/recallx`) is merged.
- `integration/recallx-final` is the staging branch for reconciling the latest frontend against current `main`.

Do not force-push `main` or delete the original feature branches during review.

## Ownership

Maitreyi owns backend API routes, configuration, database, models, schemas, services and backend tests. Pradyun owns the Streamlit frontend, Privacy Guard, frontend/security tests, demo fixtures, scripts, documentation and integration coordination. The frozen API contract remains the shared interface; any contract change requires agreement from both participants.

## Integration decisions

- Start from current `main`, not the old integration head.
- Carry the latest frontend presentation, Streamlit navigation, Overview route, workspace selector, Memory Explorer updates and flat incident-response normalization from `feat/pradyun-frontend`.
- Preserve the current `main` AI Investigation workflow, including its richer recommendation feedback controls and diagnostics. Add the frontend branch's paired Memory ON/OFF comparison without replacing those controls.
- Leave backend implementation files and the API contract unchanged during the frontend reconciliation unless a specific verified defect requires an explicitly reviewed change.
- Keep all live-provider credentials and Hindsight bank IDs backend-only.

## Verification still required

- Run Python compilation and all frontend, backend and security tests on the combined branch.
- Run the Streamlit UI in both mock mode and real API mode.
- Verify incident submission, investigation, feedback, incident history and memory search against the running FastAPI service.
- Verify live Groq analysis and Hindsight retain/recall using configured credentials.
- Verify Memory OFF performs no recall and returns no memories.
- Verify TechNova and CloudWorks cannot retrieve each other's memories.
- Verify persistence after a backend restart.
- Keep synthetic incident data separate from production systems and report only measured outcomes.

A passing mock test suite or GitHub Actions run does not establish live Groq/Hindsight functionality. PR #3 previously noted an HTTP 502 during live AI investigation; confirm whether that issue is resolved before release.
