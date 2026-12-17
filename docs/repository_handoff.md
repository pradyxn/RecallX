# RecallX Repository Handoff

## Current GitHub refs

Repository: [`pradyxn/RecallX`](https://github.com/pradyxn/RecallX)

- Shared baseline branch: `main` at `2a592db5781088aee0e9c29c8253ca63aa2b12f2`.
- Pradyun feature branch: `feat/pradyun-frontend`.
- The repository's default branch is currently `feat/pradyun-frontend`; always specify `main` explicitly when creating Maitreyi's branch or reviewing the frontend work.
- The baseline commit contains the frozen contract, examples, required folder scaffold, `.gitignore`, `.env.example`, initial `requirements.txt`, README, and the fail-closed Privacy Guard interface scaffold.

## Local checkout refresh

```bash
git fetch origin
git switch feat/pradyun-frontend
git pull --ff-only
git switch main
git pull --ff-only
```

## Maitreyi branch setup

Maitreyi should fetch the shared baseline and branch from the exact SHA:

```bash
git fetch origin
git switch -c feat/maitreyi-backend 2a592db5781088aee0e9c29c8253ca63aa2b12f2
git push -u origin feat/maitreyi-backend
```

This preserves the ownership boundary: Maitreyi owns backend API, config, database, models, schemas, services, and backend tests; Pradyun owns the Streamlit frontend, Privacy Guard, frontend/security tests, demo fixtures, scripts, docs, and integration coordination.

Create `integration/recallx` only after both feature branches have been reviewed and merged into `main`, per the master specification.

## Immersive Overview redesign

The Streamlit entry point (`frontend/app.py`) now renders a full-length RecallX landing page from `frontend/components/landing.py`. The page follows the supplied reference sequence: sticky glass navbar, hero/dashboard preview, logo marquee, bento grid, alternating workflow showcases, three capability tiers, insight cards, bottom CTA, and multi-column footer. It uses an indigo/obsidian palette, CSS liquid-glass surfaces, iridescent gradients, CSS 3D transforms, pointer-reactive tilt, and IntersectionObserver scroll reveals.

The operational Streamlit pages remain separate and accessible through the landing-page CTAs and the sidebar: Submit Incident, AI Investigation, and Memory Explorer. The dashboard preview on the landing page is illustrative UI, not live telemetry; its counts refer to the existing synthetic demo and test suite. The actual operational pages continue to use the existing API client/mock adapter.

The HTML/CSS/JS landing page is embedded with `streamlit.components.v1.html` to retain the agreed Streamlit frontend stack. GitHub Actions completed successfully on the current feature branch: Python compilation and all 42 frontend/security tests passed, and the project check wrapper completed all four checks. The earlier local browser smoke test rendered the Overview and all three workspace routes. The subsequent landing-script Unicode-regex correction is covered by a regression test; repeat a browser interaction check after pulling the latest branch. The dashboard preview is illustrative rather than live telemetry. Live FastAPI/Groq/Hindsight integration remains unverified until Maitreyi's backend is merged.
