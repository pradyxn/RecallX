# Security policy

## Reporting a vulnerability

Please do not publish an exploitable vulnerability, credential or private incident log in a public issue.

Use GitHub's private vulnerability reporting feature for this repository if it is enabled. If private reporting is unavailable, contact a repository maintainer privately and provide enough detail to reproduce the issue without disclosing real customer data or production secrets.

Include the affected commit/branch, impacted component, reproduction steps, expected and actual behavior, and any suggested mitigation. Avoid public disclosure until maintainers have had a reasonable opportunity to investigate and coordinate a fix.

## Do not commit

Never commit:

- Groq API keys or other provider credentials.
- Hindsight API keys, service access tokens or raw Hindsight bank IDs.
- Root .env, .env.backend, .env.frontend or other populated local environment files.
- SQLite database files or real incident/feedback records.
- Production logs, personal data, access tokens, private keys or customer identifiers.
- Unredacted screenshots, screen recordings or exported postmortems containing sensitive information.

Use synthetic fixtures from data/demo_incidents/ for examples and testing.

## Application security boundaries

- Privacy Guard runs on the backend and must fail closed.
- Frontend code must not load backend provider credentials or raw memory bank IDs.
- Hindsight bank selection is derived from the approved company ID by backend configuration.
- The optional X-RecallX-Token is one shared token for /api/* protection, not user authentication or role-based authorization.
- Model responses and retrieved memories are untrusted context; engineers must verify recommendations and root causes.
- RecallX does not autonomously execute remediation.

## Redaction limitations

Privacy Guard uses regular expressions and explicit token-pattern recognition. It is a basic protection layer, not a guarantee that every secret or personal-data format will be detected. Do not use production secrets or sensitive customer data in demonstrations.
