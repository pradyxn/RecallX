# RecallX architecture

This document describes the integrated code on main. For request and response payloads, see the [API reference](api.md) and [API contract](../contracts/api_contract.md).

## System context

RecallX has a Streamlit frontend, a FastAPI backend, SQLite application records, Groq structured investigation and Hindsight persistent memory. Streamlit communicates with the backend through HTTP endpoints under /api/v1; it does not import backend service/database modules.

~~~mermaid
flowchart TD
    E["Engineer"] --> UI["Streamlit pages"]
    UI -->|"HTTP /api/v1"| API["FastAPI"]
    API --> MW["Request middleware"]
    MW --> ROUTES["API routes"]
    ROUTES --> PRIV["Privacy Guard"]
    PRIV --> SQL[("SQLite")]
    ROUTES --> G["Groq engine"]
    ROUTES --> H["Hindsight memory service"]
    H --> BANKS["Company-specific Hindsight banks"]
    SQL --> ROUTES
    G --> ROUTES
    ROUTES --> UI
~~~

## Main responsibilities

| Component | Owns | Must not own |
|---|---|---|
| Streamlit frontend | Pages, session state, navigation, upload checks, client adapters and presentation | Provider credentials, raw bank IDs, direct database access |
| FastAPI | REST contract, validation, authentication middleware, orchestration and error envelopes | Frontend presentation state |
| Privacy Guard | Redaction of supported incident and feedback text | A guarantee that every possible secret is detected |
| Groq | Structured hypotheses, evidence, steps and recommendations from sanitized context | Root-cause confirmation or autonomous remediation |
| SQLite | Companies, sanitized incidents, recommendations, feedback and confirmation state | Semantic recall over historical context |
| Hindsight | Persistent retain/recall of eligible company-scoped lessons | Authoritative transactional incident state |

**Data rule:** SQLite is the source of truth. Hindsight is the memory and retrieval layer.

## Request lifecycle

1. Streamlit validates incident fields and, for file upload, checks suffix, UTF-8 encoding, null bytes and one-million-byte limit.
2. FastAPI validates the payload against Pydantic schemas. Middleware assigns or accepts a bounded X-Request-ID and logs method, path, status and elapsed time without request bodies.
3. If RECALLX_SHARED_ACCESS_TOKEN is non-empty, requests whose path starts with /api/ must provide a matching X-RecallX-Token. The health endpoint is outside this check.
4. IncidentService invokes Privacy Guard before writing an incident. Only sanitized content is stored.
5. With Memory ON, HindsightMemory validates the company ID and resolves the bank from backend-only environment variables. With Memory OFF, recall is skipped.
6. Groq receives the sanitized incident plus any allowed recalled context. Its structured response remains explicitly unconfirmed.
7. SQLite stores investigation fields and recommendation records.
8. The engineer records an outcome. Feedback text is sanitized before SQLite write; eligible outcomes are then attempted in Hindsight. A Hindsight retention failure does not roll back saved SQLite feedback.

## Investigation sequence

The Streamlit investigation page uses background jobs for progress. The synchronous route remains available for compatibility and for tooling such as the full demo seed/evaluation scripts.

~~~mermaid
sequenceDiagram
    autonumber
    actor Engineer
    participant UI as Streamlit
    participant API as FastAPI
    participant Jobs as Job registry
    participant Service as IncidentService
    participant Guard as PrivacyGuard
    participant H as Hindsight
    participant G as Groq
    participant DB as SQLite

    Engineer->>UI: Select incident and Memory ON/OFF
    UI->>API: POST /incidents/{id}/investigate/jobs
    API->>Service: Load incident / validate ID
    API->>Jobs: Register queued job
    API-->>UI: 202 job_id + queued state
    Jobs->>Service: Execute investigation in worker thread
    Service->>Guard: Sanitize stored evidence before provider use
    Guard-->>Service: sanitized content
    alt Memory enabled
        Service->>H: Recall approved company bank
        H-->>Service: Relevant memories (or unavailable warning)
    else Memory disabled
        Note over Service,H: No recall request and no historical context
    end
    Service->>G: Analyze sanitized incident and optional context
    G-->>Service: Structured hypotheses and recommendations
    Service->>DB: Persist analysis and recommendations
    Service-->>Jobs: Update stage and final result
    loop While queued/running
        UI->>API: GET /investigations/{job_id}
        API-->>UI: status, stage, progress and result
    end
    UI-->>Engineer: Display analysis for human verification
~~~

The stages surfaced by the job API and UI are sanitizing, recalling_memory, analysing and ranking_hypotheses. Queued/terminal states are also represented. Progress values are stage-based, not estimates of elapsed work.

### Job-store characteristics

The job router uses a process-local dictionary guarded by a reentrant lock and a ThreadPoolExecutor(max_workers=4). It caps active jobs at eight and retains a bounded history of up to 200 job records, pruning terminal entries as new work is queued. Cancellation is cooperative: the worker checks a cancellation request between stages; it cannot interrupt an active provider request. Once ranking/persistence has begun, cancellation is no longer accepted.

The job registry is not persisted. Restarting FastAPI clears job polling records while SQLite incidents and feedback remain intact. A multi-replica deployment needs a shared job store and coordinated worker execution.

## SQLite entity model

The diagram reflects backend/app/db/schema.sql. Investigation-job state is not a SQLite table.

~~~mermaid
erDiagram
    COMPANIES ||--o{ INCIDENTS : owns
    INCIDENTS ||--o{ RECOMMENDATIONS : produces
    INCIDENTS ||--o{ FEEDBACK : receives
    RECOMMENDATIONS o|--o{ FEEDBACK : references

    COMPANIES {
        TEXT id PK
        TEXT name
        TEXT description
    }
    INCIDENTS {
        TEXT id PK
        TEXT company_id FK
        TEXT title
        TEXT service_name
        TEXT environment
        TEXT source_type
        TEXT sanitized_content
        TEXT created_at
        TEXT status
        TEXT category
        TEXT severity
        TEXT possible_causes
        TEXT investigation_steps
        TEXT root_cause_status
        TEXT confirmed_root_cause
        TEXT resolution
        INTEGER memory_enabled
    }
    RECOMMENDATIONS {
        TEXT id PK
        TEXT incident_id FK
        TEXT title
        TEXT action
        TEXT rationale
        TEXT source_memory_ids
        TEXT status
        TEXT created_at
    }
    FEEDBACK {
        TEXT id PK
        TEXT incident_id FK
        TEXT recommendation_id FK
        TEXT outcome
        TEXT reason
        TEXT confirmed_root_cause
        TEXT resolution
        TEXT modified_recommendation
        TEXT created_at
        TEXT memory_retention_status
    }
~~~

SQLite connections enable foreign keys, use a ten-second timeout and busy timeout, and commit/rollback transactionally. Startup enables WAL mode and synchronous=NORMAL; schema initialization is idempotent and upserts the two approved companies.

## Error handling and observability

- HTTP, validation and unexpected exceptions are mapped to a consistent error/code/message/details envelope.
- Validation messages expose field names and safe messages rather than rejected input values.
- Unexpected exceptions are logged server-side with the request ID; callers receive a generic internal error.
- Responses include X-Request-ID.
- The health endpoint reports SQLite availability and whether Groq/Hindsight configuration fields are present. A provider status of configured does not prove a remote provider is reachable or that an operation will succeed.

## Company memory boundary

Only technova and cloudworks are accepted. company_memory.py maps these IDs to HINDSIGHT_TECHNOVA_BANK_ID and HINDSIGHT_CLOUDWORKS_BANK_ID on the backend. Requests never accept arbitrary bank IDs. Retrieved records without a valid source incident ID or required identity fields are ignored rather than assigned fabricated references.

## Related source files

- backend/app/main.py
- backend/app/api/routes/
- backend/app/services/incident_service.py
- backend/app/services/groq_engine.py
- backend/app/services/hindsight_memory.py
- backend/app/services/company_memory.py
- backend/app/security/privacy_guard.py
- backend/app/db/schema.sql
- backend/app/schemas/api.py
