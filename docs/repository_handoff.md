# RecallX Repository Handoff

## Current local Git refs

- Baseline on `main`: `2a592db5781088aee0e9c29c8253ca63aa2b12f2`
- Pradyun feature branch: `feat/pradyun-frontend`
- Current Pradyun branch head: `b9606c3c8d5dcaa939a2ed4af872d8bafe9139c6` (this SHA will change if more commits are added)

The baseline commit contains the frozen contract, examples, required folder scaffold, `.gitignore`, `.env.example`, initial `requirements.txt`, README, and the fail-closed Privacy Guard interface scaffold. The frontend feature branch starts from exactly that baseline.

## Publish the local repository

The connected GitHub integration can inspect and update repositories but does not expose a repository-creation operation. Create an empty GitHub repository named `RecallX` under the `pradyxn` account. Add Maitreyi as a collaborator. Do not initialize it with a README, license, or `.gitignore`, because those files are already committed locally.

Then run from the local `RecallX/` directory:

```bash
git remote add origin https://github.com/pradyxn/RecallX.git
git push -u origin main
git push -u origin feat/pradyun-frontend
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
