# RecallX API and Data Contract

**Status:** Existing request and response shapes remain backward-compatible. Any breaking change requires agreement from Pradyun and Maitreyi. The investigation job endpoints below are additive.

**Base URL:** `http://127.0.0.1:8000`  
**API prefix:** `/api/v1`  
**Content type:** JSON unless otherwise stated.
**Optional authentication:** When `RECALLX_SHARED_ACCESS_TOKEN` is configured on the backend, API requests (except `/healthz`) must include `X-RecallX-Token`. Authentication is disabled by default. The shared token is not a Groq or Hindsight credential.

## 1. Company model

```json
{
  "id": "technova",
  "name": "TechNova",
  "description": "Online order handling"
}
```

Allowed company IDs are `technova` and `cloudworks` only.

- `technova` — TechNova — Online order handling.
- `cloudworks` — CloudWorks — Cloud services, APIs and infrastructure.

The backend maps these IDs to Hindsight memory-bank IDs using server-side configuration. Clients must never submit arbitrary Hindsight bank IDs. Memory from one company must never be exposed to the other company.

## 2. Data models

All application record IDs are UUID strings. Timestamps are ISO 8601.

### Incident

| Field | Type / allowed values |
|---|---|
| `id` | UUID string |
| `company_id` | `technova` or `cloudworks` |
| `title` | string |
| `service_name` | string |
| `environment` | string |
| `source_type` | `manual` or `upload` |
| `sanitized_content` | string; sanitized only |
| `created_at` | ISO 8601 timestamp |
| `status` | `submitted`, `investigated`, `resolved`, `unresolved` |
| `category` | string or null |
| `severity` | `critical`, `high`, `medium`, `low`, or null |
| `possible_causes` | JSON array |
| `investigation_steps` | JSON array |
| `root_cause_status` | `unconfirmed` or `confirmed` |
| `confirmed_root_cause` | string or null |
| `resolution` | string or null |
| `memory_enabled` | boolean or null |

Raw incident content must not be stored in SQLite or application logs. Only sanitized incident content may be stored. Engineer-entered feedback is a separate input surface and must be sanitized before any external memory retention.

### Recommendation

| Field | Type / allowed values |
|---|---|
| `id` | UUID string |
| `incident_id` | UUID string |
| `title` | string |
| `action` | string |
| `rationale` | string |
| `source_memory_ids` | JSON array |
| `status` | `pending`, `confirmed_success`, `rejected`, `attempted_failed`, `modified`, `not_investigated` |
| `created_at` | ISO 8601 timestamp |

### Feedback

| Field | Type / allowed values |
|---|---|
| `id` | UUID string |
| `incident_id` | UUID string |
| `recommendation_id` | UUID string or null |
| `outcome` | `confirmed_success`, `rejected`, `attempted_failed`, `modified`, `not_investigated` |
| `reason` | string or null |
| `confirmed_root_cause` | string or null |
| `resolution` | string or null |
| `modified_recommendation` | string or null |
| `created_at` | ISO 8601 timestamp |
| `memory_retention_status` | `pending`, `retained`, `failed` |

### Hindsight memory metadata

Where supported by the actual Hindsight API, retain: `company_id`, `source_incident_id`, `service_name`, `incident_category`, `environment`, original recommendation, feedback outcome, confirmed root cause, successful resolution, failure context, and lesson learned. Never store secrets or unredacted logs in Hindsight. Incident content is scanned by Privacy Guard before persistence and provider calls. Engineer-entered feedback fields (`reason`, `confirmed_root_cause`, `resolution`, and `modified_recommendation`) pass through Privacy Guard before SQLite persistence and Hindsight retention. If scanning fails, feedback is not saved or retained.

SQLite is authoritative for incident records, recommendation status, and verification status. Hindsight is the persistent learned-knowledge and retrieval layer.

## 3. Endpoints

### `GET /healthz`

Response `200`:

```json
{
  "status": "ok",
  "version": "1.0.0",
  "mode": "live",
  "db": { "status": "ok" },
  "groq": { "status": "configured" },
  "hindsight": { "status": "configured" },
  "checked_at": "ISO-8601"
}
```

`db.status` is `ok` or `unavailable`; provider status is `configured` or `missing`. This endpoint reports readiness/configuration only and never returns credentials or memory-bank IDs.

### `GET /api/v1/companies`

Response `200`:

```json
{
  "items": [
    {
      "id": "technova",
      "name": "TechNova",
      "description": "Online order handling"
    },
    {
      "id": "cloudworks",
      "name": "CloudWorks",
      "description": "Cloud services and APIs"
    }
  ]
}
```

Never return Hindsight memory-bank IDs.

### `POST /api/v1/incidents`

Request:

```json
{
  "company_id": "technova",
  "title": "Order service database timeout",
  "service_name": "order-service",
  "environment": "production-simulated",
  "source_type": "manual",
  "content": "Database connection timeout..."
}
```

Allowed `source_type`: `manual`, `upload`.

Response `201`:

```json
{
  "incident": {
    "id": "UUID",
    "company_id": "technova",
    "title": "Order service database timeout",
    "service_name": "order-service",
    "environment": "production-simulated",
    "source_type": "manual",
    "created_at": "ISO-8601",
    "status": "submitted",
    "sanitized_preview": "Redacted log preview...",
    "redaction": {
      "total_redactions": 2,
      "by_type": {
        "email": 1,
        "ip": 1
      }
    }
  }
}
```

The original raw content must not appear in the response. `sanitized_preview` should be limited to a reasonable length, such as 500 characters.

### `POST /api/v1/incidents/{incident_id}/investigate`

Request:

```json
{
  "memory_enabled": true
}
```

Response:

```json
{
  "incident_id": "UUID",
  "memory_enabled": true,
  "analysis": {
    "category": "database",
    "severity": "high",
    "possible_causes": [
      {
        "id": "cause-1",
        "description": "Connection pool exhaustion",
        "log_evidence": "Relevant evidence from sanitized logs"
      }
    ],
    "investigation_steps": [
      "Inspect active database connections",
      "Check connection pool configuration"
    ],
    "root_cause_status": "unconfirmed"
  },
  "recalled_memories": [
    {
      "id": "memory-reference",
      "source_incident_id": "UUID",
      "summary": "Previous database connection-pool incident",
      "outcome": "confirmed_success",
      "relevance_reason": "Both incidents show similar database timeout behavior"
    }
  ],
  "recommendations": [
    {
      "id": "UUID",
      "title": "Inspect connection pool",
      "action": "Check active and idle connections",
      "rationale": "A similar verified incident was resolved by correcting pool configuration",
      "source_memory_ids": ["memory-reference"],
      "status": "pending"
    }
  ],
  "warnings": []
}
```

If memory is disabled, `recalled_memories` must be an empty array and no historical memories may be injected into the LLM analysis. Do not fabricate Hindsight retrieval results, memory references, or relevance scores.

### Background investigation jobs (additive)

The synchronous POST /api/v1/incidents/{incident_id}/investigate endpoint remains supported. Streamlit uses the following job endpoints to show real backend stage updates and offer cooperative cancellation.

#### POST /api/v1/incidents/{incident_id}/investigate/jobs

Request body is identical to the synchronous investigate endpoint:

```json
{ "memory_enabled": true }
```

Response 202:

```json
{
  "job_id": "UUID",
  "incident_id": "UUID",
  "status": "queued",
  "stage": "queued",
  "progress": 0,
  "memory_enabled": true,
  "result": null,
  "error": null,
  "created_at": "ISO-8601",
  "updated_at": "ISO-8601"
}
```

#### GET /api/v1/investigations/{job_id}

Returns the same job object while work proceeds. Status is one of queued, running, cancel_requested, complete, failed, or cancelled. Stage is one of sanitizing, recalling_memory, analysing, ranking_hypotheses, complete, failed, or cancelled. Progress is an integer from 0 to 100. On completion, result contains the same response shape as the synchronous investigation endpoint.

#### POST /api/v1/investigations/{job_id}/cancel

Requests cooperative cancellation. A currently running provider request cannot be forcefully interrupted; the backend checks the cancellation request at stage boundaries and does not persist the analysis if cancellation is pending before result persistence. Response is the updated job object.

Job state is held in the FastAPI process memory. A backend restart clears active and completed job polling records; SQLite incident records are unaffected. A multi-instance deployment requires a shared job store before horizontal scaling.

### `POST /api/v1/incidents/{incident_id}/feedback`

Request:

```json
{
  "recommendation_id": "UUID",
  "outcome": "confirmed_success",
  "reason": "Engineer confirmed the diagnosis",
  "confirmed_root_cause": "Database connection pool exhaustion",
  "resolution": "Corrected database pool configuration",
  "modified_recommendation": null
}
```

Allowed outcomes: `confirmed_success`, `rejected`, `attempted_failed`, `modified`, `not_investigated`.

Validation:

- `confirmed_success` must contain `confirmed_root_cause` and `resolution`.
- `rejected` must contain a `reason`.
- `attempted_failed` must contain a `reason`.
- `modified` must contain `modified_recommendation`.
- `not_investigated` must never be labelled failed.

Response:

```json
{
  "incident_id": "UUID",
  "recommendation_id": "UUID",
  "outcome": "confirmed_success",
  "memory_retained": true,
  "message": "Engineer feedback recorded"
}
```

Relevant successful and unsuccessful outcomes are retained in Hindsight with context. Rejection alone is not automatically a technical failure. A recommendation that was never investigated must not be stored as failed.

### `GET /api/v1/incidents/{incident_id}`

Returns the incident, analysis, recommendations, and feedback associated with it.

### `GET /api/v1/companies/{company_id}/incidents`

Returns one page of company-scoped history. All query parameters are optional:

| Parameter | Meaning |
|---|---|
| `limit` | Page size, 1–100 (default 10) |
| `offset` | Zero-based offset (default 0) |
| `q` | Search title, service, or status (max 160 characters) |
| `status` | `submitted`, `investigated`, `resolved`, or `unresolved` |
| `severity` | `critical`, `high`, `medium`, or `low` |
| `service` | Exact service-name filter |
| `sort` | `newest` (default), `oldest`, or `severity` |

The response includes the total number of matching records before pagination:

```json
{
  "total": 127,
  "items": [
    {
      "id": "UUID",
      "company_id": "technova",
      "title": "Order service timeout",
      "service_name": "order-service",
      "environment": "production-simulated",
      "created_at": "ISO-8601",
      "severity": "high",
      "status": "unresolved"
    }
  ]
}
```

The endpoint always filters by the path's approved company ID before applying caller-supplied filters.

### `GET /api/v1/memories/search?company_id=technova&q=database%20timeout&limit=5`

Returns actual Hindsight retrieval results for the selected company:

```json
{
  "company_id": "technova",
  "items": [
    {
      "id": "memory-reference",
      "source_incident_id": "UUID",
      "summary": "Previously resolved database timeout",
      "outcome": "confirmed_success",
      "relevance_reason": "Similar service and error behavior"
    }
  ]
}
```

The backend selects the memory bank configured for that company. Never trust a bank ID from the request.

## 4. Error contract

All API errors use this envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Readable explanation",
    "details": {}
  }
}
```

Expected HTTP status codes:

| Status | Code |
|---|---|
| 400 | `INVALID_REQUEST` |
| 401 | `HTTP_ERROR` (shared token missing or invalid) |
| 404 | `NOT_FOUND` |
| 413 | `CONTENT_TOO_LARGE` |
| 422 | `VALIDATION_ERROR` |
| 429 | `RATE_LIMITED` |
| 500 | `INTERNAL_ERROR` |
| 502 | `UPSTREAM_LLM_ERROR` |
| 503 | `PRIVACY_SCAN_FAILED` or `HINDSIGHT_UNAVAILABLE` |

Do not leak stack traces, API keys, raw logs, or secrets in API error messages. FastAPI validation errors must be converted to the fixed error envelope.

## 5. Privacy requirements

The backend Privacy Guard scans and redacts at least:

- Email addresses.
- IPv4 addresses.
- Password assignments.
- API keys.
- Configured custom patterns.

Stable module interface: `backend/app/security/privacy_guard.py` exposes `PrivacyGuard`, `RedactionResult`, and `PrivacyScanError`. `PrivacyGuard.sanitize(text: str)` returns a `RedactionResult` with `sanitized_text`, `redactions_by_type`, and `total_redactions`.

If scanning fails, raise `PrivacyScanError`, do not persist raw incident content, do not call Groq, do not call Hindsight, and return a safe error response. Feedback free-text fields are sanitized before persistence and retention. Regex redaction is a basic privacy layer, not a guarantee against every possible secret leak. Backend scanning is mandatory; frontend-only redaction is insufficient.

## 6. Fixed demonstration cases

1. **TechNova — first database timeout:** no relevant memory at first; Groq proposes possible connection-pool exhaustion; engineer verifies; successful resolution is retained.
2. **TechNova — similar database failure:** recall the first incident; explain the historical evidence; engineer verifies.
3. **CloudWorks — payment API HTTP 502:** do not force an irrelevant database match; investigate gateway, proxy, deployment, and network hypotheses.
4. **TechNova — database timeout with network root cause:** connection-pool recommendation is investigated but unsuccessful in this context; engineer confirms network connectivity as the actual cause; retain negative outcome with conditions. Do not generalize that the recommendation universally fails.

All incidents are synthetic. No autonomous production remediation is allowed. Root causes suggested by Groq remain unconfirmed until an engineer verifies them.

## 7. Memory ON/OFF experiment

Memory ON retrieves relevant Hindsight memories, injects historical context into analysis, and presents relevance explanations. Memory OFF performs no retrieval, injects no historical context, and returns an empty `recalled_memories` list.

Hold the incident input, Groq model, system prompt, output schema, and analysis settings fixed. Retention and recall are separate operations; do not let a test incident contaminate its own comparison before both evaluation runs complete.

Measure Recall@1 over five retrieval queries, root-cause accuracy, and time to useful diagnosis. Use actual measured results; never invent improvement percentages.
