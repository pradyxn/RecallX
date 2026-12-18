# RecallX Live Demonstration Script

## Demonstration objective

Show how RecallX moves from a new incident to an engineer-verified outcome, then uses that outcome as company-scoped context for a later investigation. The live application uses the configured FastAPI backend, Groq, and Hindsight services. Mock mode is a separate fallback for UI development and must never be presented as live provider output.

## Before the demonstration

- Start the FastAPI backend with `RECALLX_API_MODE=live`.
- Start Streamlit with `RECALLX_API_MODE=real` and `FRONTEND_BACKEND_URL` pointing to the backend.
- Confirm `/healthz` reports database, Groq and Hindsight status separately, and that the configured providers are reachable.
- Use synthetic incident data and the `production-simulated` environment label.
- Use a resettable demonstration database. The seed script creates records through the public API; repeated runs create additional incidents.
- Confirm that a feedback response reports successful retention and that the corresponding memory is visible through Memory Explorer before claiming that a lesson was retained.
- Do not enter credentials, tokens, personal data, or production secrets in incident content or engineer feedback.

## Storyline

### 1. First TechNova database timeout — establish a baseline

Submit `01_technova_first_database_timeout.log` for TechNova / `order-service`. Turn Memory ON and show that there is no relevant prior incident yet. Show the live stage sequence (sanitizing, recalling memory, analysing, ranking hypotheses), then review the unconfirmed Groq hypothesis and its log evidence. The root cause remains unconfirmed until the engineer validates connection metrics. Record the verified pool-exhaustion cause and successful pool-configuration fix through the feedback control.

### 2. Similar TechNova timeout — demonstrate memory retrieval

Submit `02_technova_similar_database_timeout.log`. Turn Memory ON. Show the earlier TechNova incident returned by Hindsight, its source incident reference, recorded outcome, and relevance explanation. Compare the historical evidence with the current logs. The previous fix is a lead, not proof that the new incident has the same cause.

### 3. CloudWorks payment 502 — demonstrate company scoping

Submit `03_cloudworks_payment_gateway_502.log` under CloudWorks. Show that TechNova's database history is not supplied to the CloudWorks investigation. Review gateway, proxy/load-balancer, deployment, and network hypotheses. After the engineer verifies the gateway outcome, record the successful resolution in CloudWorks' own memory scope.

### 4. TechNova timeout with a network root cause — demonstrate contextual negative learning

Submit `04_technova_network_root_cause.log`. Inspect the pool-oriented recommendation, then compare it with network telemetry and packet-loss evidence. Record that the pool recommendation was attempted but did not resolve this incident, and record the verified network cause. Explain why one unsuccessful recommendation must not become a universal rule.

### 5. Memory Explorer

Search TechNova and CloudWorks independently. Show the source incidents, outcomes, verified root causes, fixes, and unsuccessful suggestions with their context. Confirm that the company selector preserves the selected company's scope.

## Memory ON/OFF comparison

Use the same incident input and analysis settings for both runs.

- **Memory ON:** the backend retrieves historical memories from the selected company's Hindsight bank and supplies relevant context to Groq.
- **Memory OFF:** the backend skips historical retrieval, injects no historical context, and returns an empty `recalled_memories` list.

Do not submit feedback for the evaluation incident until both runs are complete. Present only measured Recall@1, reviewed root-cause results, and diagnosis times from `scripts/evaluate_memory.py`. Do not invent improvement percentages.

## Technical explanation

- Streamlit owns the interface and calls FastAPI through the shared REST contract.
- FastAPI validates requests and applies Privacy Guard to incident content before persistence or provider calls.
- SQLite is the authoritative application store for incidents, recommendations, feedback, and verification state.
- Groq generates structured investigation hypotheses and recommendations.
- Hindsight retrieves and retains company-scoped engineering knowledge.
- Engineer verification determines whether an outcome is eligible to become a trusted learning signal.

## Investigation progress and cancellation

The live workspace queues a background job and polls its stage and progress. The Cancel control requests cooperative cancellation; a currently running Groq request is allowed to return, but the backend checks the cancellation flag before persisting the investigation result. Job state is in the FastAPI process and is reset on backend restart. In mock mode, stages and investigation output are synthetic and remain explicitly labelled as mock data.

## Safety and honesty notes

- All bundled sample logs are synthetic.
- Distinguish live provider responses from mock/demo data.
- Do not claim a memory was retained unless the API response and Memory Explorer confirm it.
- Do not describe an AI hypothesis or retrieved memory as a confirmed root cause.
- Recommendations are not executed automatically.
- Regex redaction is not guaranteed to detect every possible secret.
- Feedback fields (`reason`, `confirmed_root_cause`, `resolution`, and `modified_recommendation`) pass through the backend Privacy Guard before SQLite persistence and Hindsight retention. A scanner failure fails closed and prevents the feedback save.
