# RecallX live demonstration script

## Objective and timing

Show how an incident becomes an engineer-verified lesson and how a later investigation can recall that lesson within the correct company scope.

Suggested run time: **6–8 minutes**. Provider response times vary; do not promise fixed latency.

## Before the demonstration

- Start FastAPI in backend mode \`live\` and Streamlit in frontend mode \`real\`.
- Confirm \`/healthz\` reports the database ready and check Groq/Hindsight configuration fields.
- Confirm Hindsight is reachable and both company banks are configured.
- Use a resettable demonstration database and synthetic fixtures only.
- Do not enter production credentials, tokens, personal data or customer incident logs.
- Verify feedback retention and Memory Explorer search before claiming a lesson was retained.
- If an external provider is unavailable or rate-limited, disclose it. A mock-mode UI walk-through is not a live-provider demonstration.

## Seed options

### Overview: intake-only loader

Set \`RECALLX_ENABLE_DEMO_SEED=true\` for the Streamlit process and use \`RECALLX_API_MODE=real\`. Overview then exposes **Load demo scenario**.

This invokes \`scripts/seed_demo.py --intake-only\`. It checks that both TechNova and CloudWorks have no incidents, then creates the four synthetic incident records through the public API. It does **not** run AI investigations or retain Hindsight memories.

### Full synthetic seed

The full script requires explicit opt-in and live frontend API mode:

\`\`\`powershell
$env:RECALLX_API_MODE = "real"
$env:FRONTEND_BACKEND_URL = "http://127.0.0.1:8000"
$env:RECALLX_ENABLE_DEMO_SEED = "true"
python scripts/seed_demo.py
\`\`\`

It checks health and both company scopes, creates the four incidents, investigates them synchronously and submits synthetic feedback when recommendations are returned. It refuses to seed if either company already has incidents. Confirm actual retention/search after the script; script completion alone does not prove every memory is retrievable.

Append \`--intake-only\` to create records without AI or memory retention.

## Timed walkthrough

### 0:00–0:45 — Home: introduce the learning loop

Show the five stages:

1. Incident submitted
2. AI investigation
3. Engineer verification
4. Memory retained
5. Future recall

Explain that AI suggestions remain hypotheses until a person verifies them.

### 0:45–1:30 — Overview: company workspace

Open Overview and inspect the summary metrics, attention queue and incident history. Select TechNova, then CloudWorks, to show the company selector and isolated incident history.

### 1:30–2:30 — Submit: first TechNova timeout

Submit \`01_technova_first_database_timeout.log\` for TechNova / \`order-service\`. Explain that the backend Privacy Guard sanitizes evidence before storage or provider use. Search for similar past incidents. In a clean demo environment, no earlier TechNova incident should be available yet.

### 2:30–3:30 — Investigate: establish a baseline

Run investigation and review the stage progress, severity, ranked hypotheses, log evidence and investigation steps. The fixture's expected cause is database connection-pool exhaustion, but the model's hypothesis is not confirmation. Record an engineer-verified root cause and resolution only after reviewing the supporting scenario.

### 3:30–4:30 — Similar TechNova incident: demonstrate recall

Submit \`02_technova_similar_database_timeout.log\`. Search historical incidents and show the first incident's source reference and recorded outcome. Compare evidence, and emphasize that a similar symptom is a lead rather than proof of an identical cause.

### 4:30–5:15 — CloudWorks 502: demonstrate company boundaries

Submit \`03_cloudworks_payment_gateway_502.log\` under CloudWorks / \`payment-api\`. Show that TechNova database history is not supplied to CloudWorks. Review gateway/upstream hypotheses and record only the outcome supported by the synthetic scenario.

### 5:15–6:15 — TechNova network incident: contextual negative learning

Submit \`04_technova_network_root_cause.log\`. The fixture describes network connectivity interruption between application and database subnets. Show why a pool-oriented suggestion may fail in this particular context. Record \`attempted_failed\` with the packet-loss evidence rather than treating one unsuccessful attempt as a universal rule.

### 6:15–7:15 — Memory Explorer: close the loop

Search TechNova and CloudWorks separately. Show source incident references, recorded outcomes and relevance context. Reiterate that historical memory informs the investigation but does not decide the present root cause.

## Memory ON/OFF comparison

Use the same incident and analysis settings for both runs. Complete the pair before submitting feedback for that evaluation incident, so the case cannot retain its own result before its comparison.

- **Memory ON:** the backend recalls historical records from the selected company's Hindsight bank and includes relevant context in the analysis request.
- **Memory OFF:** the backend skips recall, injects no historical memory and returns an empty \`recalled_memories\` list.

Report only measured observations from \`scripts/evaluate_memory.py\`. Do not invent improvements in accuracy, recall or diagnosis time.

## Fixture reference

The canonical source is \`data/demo_incidents/manifest.json\`.

| Fixture | Company / service | Expected cause in manifest |
|---|---|---|
| \`01_technova_first_database_timeout.log\` | TechNova / \`order-service\` | Database connection-pool exhaustion |
| \`02_technova_similar_database_timeout.log\` | TechNova / \`order-service\` | Database connection-pool exhaustion |
| \`03_cloudworks_payment_gateway_502.log\` | CloudWorks / \`payment-api\` | Payment gateway upstream failure |
| \`04_technova_network_root_cause.log\` | TechNova / \`order-service\` | Network connectivity interruption between application and database subnets |

These expected labels are fixture metadata, not model measurements. Review the actual logs and provider output during the demo.
