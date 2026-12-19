# API reference

The FastAPI application exposes one health route and ten API routes under /api/v1. The implementation is in backend/app/api/routes/ and schemas are in backend/app/schemas/api.py. The shared contract remains [contracts/api_contract.md](../contracts/api_contract.md).

## Base URL and authentication

Local default: http://127.0.0.1:8000

When RECALLX_SHARED_ACCESS_TOKEN is non-empty, every request whose path starts with /api/ must include:

~~~http
X-RecallX-Token: <shared-token>
~~~

The middleware uses constant-time comparison. If the token is blank, authentication is disabled. GET /healthz is outside /api/ and does not require the token.

## Endpoint index

| Method | Path | Purpose | Auth |
|---|---|---|---|
| GET | /healthz | Database and provider configuration status | Public |
| GET | /api/v1/companies | List approved companies | Optional shared token |
| POST | /api/v1/incidents | Create sanitized incident | Optional shared token |
| GET | /api/v1/incidents/{incident_id} | Retrieve incident, analysis, recommendations and feedback | Optional shared token |
| GET | /api/v1/companies/{company_id}/incidents | Company-scoped incident history | Optional shared token |
| POST | /api/v1/incidents/{incident_id}/investigate | Synchronous investigation | Optional shared token |
| POST | /api/v1/incidents/{incident_id}/investigate/jobs | Queue background investigation | Optional shared token |
| GET | /api/v1/investigations/{job_id} | Poll job state | Optional shared token |
| POST | /api/v1/investigations/{job_id}/cancel | Request cooperative cancellation | Optional shared token |
| POST | /api/v1/incidents/{incident_id}/feedback | Save engineer feedback and attempt memory retention | Optional shared token |
| GET | /api/v1/memories/search | Search company-scoped Hindsight memories | Optional shared token |

## Request and response details

### GET /healthz

Returns status, API version, backend mode, SQLite state, Groq configuration state, Hindsight configuration state and a timestamp. SQLite state is ok or unavailable; provider states are configured or missing.

This is a configuration/readiness summary, not an external provider ping. The route may return HTTP 200 with status degraded if SQLite is unavailable.

### GET /api/v1/companies

Returns the approved company identifiers only:

- technova — TechNova
- cloudworks — CloudWorks

Hindsight bank IDs are never returned.

### POST /api/v1/incidents

Request fields are company_id, title, service_name, environment, source_type and content. company_id must be technova or cloudworks; source_type is manual or upload. The current schema requires non-empty title, service, environment and content.

Example request is available at [incident_create_request.json](../contracts/examples/incident_create_request.json).

~~~bash
curl -X POST http://127.0.0.1:8000/api/v1/incidents \
  -H "Content-Type: application/json" \
  -d '{
    "company_id": "technova",
    "title": "Order service database timeout",
    "service_name": "order-service",
    "environment": "production-simulated",
    "source_type": "manual",
    "content": "ERROR database connection timeout after 30000ms"
  }'
~~~

The route's Pydantic response model is currently flat: id, company_id, title, service_name, environment, source_type, created_at, status, sanitized_preview and redaction. The checked-in contracts/examples/incident_create_response.json is wrapped under an incident key; the frontend API adapter normalizes the raw flat response into its internal incident envelope. Treat the live route schema as authoritative for wire-level behavior until the fixture/contract is reconciled in a separately reviewed contract change.

Expected HTTP status: 201. Raw incident content is not returned; sanitized_preview is capped at 500 characters.

### POST /api/v1/incidents/{incident_id}/investigate

Request body:

~~~json
{
  "memory_enabled": true
}
~~~

The synchronous route returns an investigation response containing incident_id, memory_enabled, structured analysis, recalled_memories, recommendations and warnings.

~~~bash
curl -X POST "http://127.0.0.1:8000/api/v1/incidents/INCIDENT_UUID/investigate" \
  -H "Content-Type: application/json" \
  -d '{"memory_enabled": true}'
~~~

When memory_enabled is false, no Hindsight recall is performed and recalled_memories is empty. AI-suggested root causes remain unconfirmed.

### Background investigation jobs

The Streamlit investigation page uses the additive job routes to display real stage updates and allow cooperative cancellation.

Start:

~~~bash
curl -X POST "http://127.0.0.1:8000/api/v1/incidents/INCIDENT_UUID/investigate/jobs" \
  -H "Content-Type: application/json" \
  -d '{"memory_enabled": true}'
~~~

Expected HTTP status: 202. The response includes job_id, incident_id, status, stage, progress, memory_enabled, result, error, created_at and updated_at.

Poll:

~~~bash
curl "http://127.0.0.1:8000/api/v1/investigations/JOB_UUID"
~~~

Cancel:

~~~bash
curl -X POST "http://127.0.0.1:8000/api/v1/investigations/JOB_UUID/cancel"
~~~

Cancellation is cooperative and checked at stage boundaries. An active provider request cannot be forcefully interrupted. Job state is process-local and is lost on backend restart.

### POST /api/v1/incidents/{incident_id}/feedback

Feedback outcomes are confirmed_success, rejected, attempted_failed, modified and not_investigated.

Validation requirements:

| Outcome | Required fields |
|---|---|
| confirmed_success | confirmed_root_cause and resolution |
| rejected | reason |
| attempted_failed | reason |
| modified | modified_recommendation |
| not_investigated | No required field; never treated as a technical failure |

Example request shape is in [feedback_request.json](../contracts/examples/feedback_request.json).

~~~bash
curl -X POST "http://127.0.0.1:8000/api/v1/incidents/INCIDENT_UUID/feedback" \
  -H "Content-Type: application/json" \
  -d '{
    "recommendation_id": "RECOMMENDATION_UUID",
    "outcome": "confirmed_success",
    "reason": "Engineer confirmed the diagnosis",
    "confirmed_root_cause": "Database connection pool exhaustion",
    "resolution": "Corrected database pool configuration",
    "modified_recommendation": null
  }'
~~~

Feedback free-text is sanitized before SQLite persistence. SQLite feedback is saved before eligible Hindsight retention is attempted; a retention failure does not erase the application record. not_investigated is not retained as a failure.

### GET /api/v1/incidents/{incident_id}

Returns the incident, analysis (when available), recommendations and feedback.

### GET /api/v1/companies/{company_id}/incidents

Returns history for one approved company. Query parameters:

| Parameter | Default | Validation / purpose |
|---|---:|---|
| limit | 50 | Integer 1–100 |
| offset | 0 | Integer >= 0 |
| q | Empty | Searches title, service name and status; maximum 160 characters |
| status | None | submitted, investigated, resolved or unresolved |
| severity | None | critical, high, medium or low |
| service | None | Exact service name |
| sort | newest | newest, oldest or severity |

The route validates company_id, then filters by that company before applying filters and pagination. It returns items and total, where total is the count before pagination.

### GET /api/v1/memories/search

Required query parameters: company_id (technova or cloudworks) and q (1–1000 characters). Optional limit defaults to 5 and must be between 1 and 20.

~~~bash
curl -G "http://127.0.0.1:8000/api/v1/memories/search" \
  --data-urlencode "company_id=technova" \
  --data-urlencode "q=database connection timeout" \
  --data-urlencode "limit=5"
~~~

The backend selects the bank from its company map. Arbitrary Hindsight bank IDs are not accepted. Incomplete returned records without a valid source incident ID or required identity fields are skipped.

## Error envelope

API errors use the following shape:

~~~json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Safe explanatory message",
    "details": {}
  }
}
~~~

| HTTP status | Code / meaning |
|---|---|
| 400 | INVALID_REQUEST |
| 401 | HTTP_ERROR (missing or invalid shared token) |
| 404 | NOT_FOUND |
| 413 | CONTENT_TOO_LARGE |
| 422 | VALIDATION_ERROR |
| 429 | RATE_LIMITED |
| 500 | INTERNAL_ERROR |
| 502 | UPSTREAM_LLM_ERROR |
| 503 | PRIVACY_SCAN_FAILED, HINDSIGHT_UNAVAILABLE or SERVICE_UNAVAILABLE |

Unexpected exception details and raw request bodies are not returned to API callers.

## Contract and examples

- [Shared API contract](../contracts/api_contract.md)
- [Incident create request](../contracts/examples/incident_create_request.json)
- [Incident create response fixture](../contracts/examples/incident_create_response.json)
- [Investigation request](../contracts/examples/investigate_request.json)
- [Feedback request](../contracts/examples/feedback_request.json)

The contract/examples response wrapper mismatch described above is a known source-vs-fixture discrepancy; do not silently use the frontend's normalized shape as the raw HTTP response.
