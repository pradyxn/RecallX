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

The HTML/CSS/JS landing page is embedded with `streamlit.components.v1.html` to retain the agreed Streamlit frontend stack. Install the project requirements and launch with `streamlit run frontend/app.py` to verify it in a browser. Browser-level rendering has not been verified in this build environment because Streamlit is not installed here; Python compilation and the automated test suite pass.
