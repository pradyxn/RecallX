# RecallX repository handoff

## Repository and baseline

- Repository: [pradyxn/RecallX](https://github.com/pradyxn/RecallX)
- Default branch: \`main\`
- Inspected main baseline for this documentation set: \`5f9f6420f47b6bdff0c0fca3b0fd2733046aa2a6\` (\`small fixes\)).
- Use \`main\` as the shared baseline for new development. Historical feature/integration branches may be behind it.

The baseline contains the integrated Streamlit frontend and FastAPI backend, the Submit-page syntax correction and routing hardening committed as \`40e470a\`, and the final landing principle-card grid adjustment committed as \`5f9f642\`.

## Merged pull requests

| PR | Summary | Source branch |
|---:|---|---|
| [#2](https://github.com/pradyxn/RecallX/pull/2) | Backend foundation, API routes and memory services | \`feat/maitreyi-backend-v2\` |
| [#3](https://github.com/pradyxn/RecallX/pull/3) | Frontend/backend integration | \`integration/recallx\` |
| [#4](https://github.com/pradyxn/RecallX/pull/4) | Final frontend reconciliation | \`integration/recallx-final\` |
| [#5](https://github.com/pradyxn/RecallX/pull/5) | Record final integration status | \`docs/recallx-merged-status\` |
| [#6](https://github.com/pradyxn/RecallX/pull/6) | Streamlit navigation and fresh-clone database startup | \`fix/streamlit-navigation-db-startup\` |
| [#7](https://github.com/pradyxn/RecallX/pull/7) | Restore landing interactions and starfield | \`fix/landing-iframe-controls-indigo-stars\` |
| [#8](https://github.com/pradyxn/RecallX/pull/8) | Landing scroll and workspace UI | \`fix/consistent-scroll-and-workspace-design\` |
| [#9](https://github.com/pradyxn/RecallX/pull/9) | Feedback Privacy Guard | \`fix/feedback-privacy-guard\` |
| [#10](https://github.com/pradyxn/RecallX/pull/10) | Realtime engineering workflow polish | \`polish/realtime-ready\` |
| [#11](https://github.com/pradyxn/RecallX/pull/11) | Visual system repair | \`fix/visual-polish\` |
| [#12](https://github.com/pradyxn/RecallX/pull/12) | Memory relevance and company attribution | \`feat/memory-relevance-intelligence\` |
| [#13](https://github.com/pradyxn/RecallX/pull/13) | Unified green UI shell and navigation | \`fix/unified-green-ui-shell\` |
| [#14](https://github.com/pradyxn/RecallX/pull/14) | Investigation toast icon fix | \`fix/investigation-toast-icon\` |
| [#15](https://github.com/pradyxn/RecallX/pull/15) | Targeted UI fixes | \`fix/targeted-ui-polish\` |

PR #1 was closed without merging. It was an earlier frontend-only proposal superseded by the integrated work.

This README and documentation refresh is proposed in [PR #16 — documentation refresh](https://github.com/pradyxn/RecallX/pull/16).

## Historical branches

The following branch names were present during this inspection. Their existence does not imply that they are current or suitable as a new base:

- \`docs/recallx-merged-status\`
- \`feat/maitreyi-backend\`
- \`feat/maitreyi-backend-v2\`
- \`feat/memory-relevance-intelligence\`
- \`feat/pradyun-frontend\`
- \`fix/consistent-scroll-and-workspace-design\`
- \`fix/feedback-privacy-guard\`
- \`fix/investigation-toast-icon\`
- \`fix/landing-iframe-controls-indigo-stars\`
- \`fix/streamlit-navigation-db-startup\`
- \`fix/targeted-ui-polish\`
- \`fix/unified-green-ui-shell\`
- \`fix/visual-polish\`
- \`integration/recallx\`
- \`integration/recallx-final\`
- \`main\`
- \`polish/realtime-ready\`

Branch status changes over time. Fetch and compare with \`origin/main\` before reviving or merging historical work.

## Runtime boundaries

- Backend mode: \`RECALLX_API_MODE=mock|live\`.
- Frontend mode: \`RECALLX_API_MODE=mock|real\`.
- Live frontend calls FastAPI through \`FRONTEND_BACKEND_URL\`.
- Provider credentials and Hindsight bank IDs are backend-only.
- SQLite is the source of truth; Hindsight is the persistent memory/retrieval layer.
- Optional shared token protects \`/api/*\`; it is not user identity or role-based authorization.

## Operational limitations

- Investigation job state is process-local and disappears when FastAPI restarts.
- Multiple backend replicas need a shared job store/queue.
- SQLite is a single-node application database in this deployment.
- Privacy Guard is regex-based and cannot guarantee detection of every sensitive format.
- \`/healthz\` reports configuration presence and SQLite state; it does not prove external provider reachability.

## Validation record

The source inventory at the inspected baseline contains 25 test files, 193 test functions and 199 pytest cases after expansion of two parametrized functions. The main quality workflow for commit \`5f9f642\` completed successfully. Consult the documentation PR's own checks before treating this documentation revision as validated.

The documentation authoring environment could inspect GitHub source but could not clone the repository due unavailable outbound DNS/network access. It did not run local pytest or Playwright screenshot capture. No new browser screenshot is represented as generated or reviewed.

## Team

- **Pradyun Marukala — frontend:** [GitHub](https://github.com/pradyxn)
- **Maitreyi — backend:** [GitHub](https://github.com/maitreyi0622)
