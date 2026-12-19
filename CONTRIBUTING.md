# Contributing to RecallX

Thank you for helping improve RecallX. Keep changes small, reviewable and grounded in the existing API and privacy boundaries.

## Branching

- Start from the latest main branch.
- Use a focused branch name, for example feat/<short-name>, fix/<short-name> or docs/<short-name>.
- Do not develop directly on main.
- Do not reuse an old branch without first checking whether it is behind main and whether its work is still relevant.

## Pull request checklist

Before opening a PR:

- [ ] State the problem and the behavior that changes.
- [ ] Keep frontend-to-backend communication on the FastAPI REST boundary.
- [ ] Preserve company isolation: only approved company IDs may select server-configured memory banks.
- [ ] Preserve fail-closed Privacy Guard behavior for incident and feedback text.
- [ ] Do not add secrets, API keys, bank IDs or live incident data.
- [ ] Update the API contract and examples when a request/response contract intentionally changes.
- [ ] Add or update focused tests.
- [ ] Run python -m pytest -q tests.
- [ ] Run python scripts/run_checks.py.
- [ ] Mark browser/live-provider checks as not run when they were not run.
- [ ] Review screenshots at desktop and mobile sizes for visual changes.

## API contract stability

contracts/api_contract.md is the shared request/response contract. Keep changes backward-compatible where possible. A breaking change must be discussed with maintainers and coordinated across the frontend adapter, backend schemas/routes and tests. Do not silently change response envelopes, enum values, company IDs or memory metadata semantics.

## Reporting verification honestly

Use these labels consistently:

- **Mock:** simulated frontend/API behavior. Not Groq output or Hindsight retrieval/retention.
- **Automated test:** a test ran against its stated fixtures, fakes or test database.
- **Live:** a request was exercised against the configured FastAPI and external provider services.
- **Source inspection:** implementation was reviewed but not executed.
- **Browser verified:** the interaction was exercised in a real browser and the relevant result was observed.

Do not claim live-provider, visual or browser verification based only on source assertions or a successful compile.

## Code boundaries

- Keep Groq and Hindsight credentials and bank IDs on the backend.
- Do not bypass PrivacyGuard or persist raw incident evidence.
- Keep SQLite application records authoritative; use Hindsight for semantic memory.
- Treat provider output and retrieved memories as untrusted context.
- Do not add autonomous production remediation without a separately reviewed safety design.

## Documentation

Update relevant guides when behavior, setup, configuration or known limitations change. Keep commands consistent with Makefile targets and scripts. Do not add a license file until maintainers select a license.
