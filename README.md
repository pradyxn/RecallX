# RecallX — AI Incident Response & Learning Platform

RecallX is a privacy-aware incident-response and learning platform for software engineering teams. It analyzes sanitized incident logs, retrieves relevant engineer-verified historical outcomes from separate company memory banks, and presents investigation guidance while keeping engineers in control.

## Project status

This repository follows the frozen master specification. The shared baseline contains the API contract, environment template, dependency manifest, repository hygiene rules, and fail-closed Privacy Guard interface. Frontend implementation and integration work are maintained by Pradyun on `feat/pradyun-frontend`; backend services are maintained by Maitreyi on `feat/maitreyi-backend`.

## Initial setup

1. Use Python 3.11 or newer.
2. Create and activate a virtual environment.
3. Install `requirements.txt`.
4. Copy `.env.example` to `.env` and fill backend-only credentials locally.
5. Start the FastAPI backend and Streamlit frontend using the commands documented in the completed setup section below.

The API contract is frozen in [`contracts/api_contract.md`](contracts/api_contract.md). Do not change endpoint paths, request/response field names, data models, or company identifiers without agreement from both participants and a documented contract update.

## Current limitations

- The shared baseline does not contain Groq or Hindsight service implementations.
- Hindsight SDK imports and methods must be verified against its current official documentation before backend implementation.
- Privacy Guard's baseline scaffold intentionally raises `PrivacyScanError` until Pradyun's real implementation replaces the scaffold on the frontend feature branch.
- No production systems are connected; all demonstration incidents are synthetic.
