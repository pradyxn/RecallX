# RecallX Judge Demonstration Script

## Preparation

- Use synthetic data only and the `production-simulated` environment label.
- Confirm the backend health endpoint, Groq configuration, and both Hindsight company banks.
- Set `RECALLX_API_MODE=real` and `FRONTEND_BACKEND_URL` to the running FastAPI URL.
- Run `python scripts/seed_demo.py` only against a resettable demonstration database and verify that successful/unsuccessful feedback was actually retained in Hindsight.
- Do not describe mock results as real analysis or memory retrieval.

## Storyline

### 1. First TechNova database timeout — establish a baseline

Submit `01_technova_first_database_timeout.log` for TechNova / `order-service`. Explain that the first investigation should have no relevant historical memory. Review the possible connection-pool hypothesis and its evidence. The root cause remains unconfirmed until the engineer validates connection metrics. Record the verified pool-exhaustion cause and successful pool-configuration fix through the feedback control.

### 2. Similar TechNova timeout — demonstrate learning

Submit `02_technova_similar_database_timeout.log`. Turn Memory ON. Show the first incident in recalled history, including its source incident reference, successful outcome, and explanation of why it is relevant. The agent should recommend checking the pool configuration while making clear that the engineer must verify the conditions.

### 3. CloudWorks payment 502 — demonstrate company isolation

Submit `03_cloudworks_payment_gateway_502.log` under CloudWorks. Show that TechNova's database memory is not injected into CloudWorks. Review gateway, proxy/load-balancer, deployment, and network hypotheses. The agent must not force an irrelevant database memory match. After the engineer verifies the gateway outcome, record its successful resolution so CloudWorks learns within its own bank.

### 4. TechNova timeout with a network root cause — demonstrate contextual negative learning

Submit `04_technova_network_root_cause.log`. Show that a pool-oriented recommendation is a reasonable hypothesis, then inspect network telemetry and packet-loss evidence. Record that the pool recommendation was attempted but unsuccessful in this case and that network connectivity was the verified cause. Emphasize that one unsuccessful recommendation must not be generalized into a universal rule.

### 5. Memory Explorer

Search each company independently. Show source incidents, outcomes, verified root causes, fixes, rejected or unsuccessful suggestions, and the context attached to lessons. Confirm that the company selector controls the history and memory endpoint scope.

## Memory ON/OFF explanation

Use the same incident input, Groq model, system prompt, output schema, and analysis settings for both runs. With Memory ON, the backend retrieves that company's Hindsight memories and injects relevant history into analysis. With Memory OFF, it performs no historical retrieval, injects no historical context, and returns `recalled_memories: []`. Do not retain the test incident until both runs are complete. Present only measured Recall@1, reviewed root-cause results, and measured diagnosis times from `scripts/evaluate_memory.py`; do not invent improvement percentages.

## Safety and honesty notes

- All sample logs are synthetic.
- Do not claim Hindsight retention succeeded unless the backend response and Memory Explorer verify it.
- Do not describe AI hypotheses as confirmed root causes.
- Do not imply recommendations are executed automatically.
- Do not imply regex redaction guarantees that all secrets are detected.
