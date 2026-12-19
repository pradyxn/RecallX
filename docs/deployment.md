# Deployment

## Deployment model

RecallX is provided as two containers:

- backend: FastAPI, Groq/Hindsight integrations and SQLite application records.
- frontend: Streamlit interface, configured to call the backend over the Docker network.

docker-compose.yml builds them from the root Dockerfile and frontend/Dockerfile. The Compose stack exposes port 8000 for the API and 8501 for Streamlit.

## Environment files

Create local private copies:

~~~bash
cp .env.backend.example .env.backend
cp .env.frontend.example .env.frontend
~~~

Backend file:
- RECALLX_API_MODE=live
- GROQ_API_KEY and optional GROQ_MODEL
- HINDSIGHT_BASE_URL and HINDSIGHT_API_KEY
- HINDSIGHT_TECHNOVA_BANK_ID and HINDSIGHT_CLOUDWORKS_BANK_ID
- DATABASE_PATH=/app/data/recallx.db
- BACKEND_HOST=0.0.0.0 and BACKEND_PORT=8000
- Optional RECALLX_SHARED_ACCESS_TOKEN

Frontend file:
- RECALLX_API_MODE=real
- FRONTEND_BACKEND_URL=http://backend:8000
- Optional matching RECALLX_SHARED_ACCESS_TOKEN
- Optional RECALLX_ENABLE_DEMO_SEED=false

Do not place Groq/Hindsight keys or raw bank IDs in the frontend file. Do not commit populated env files.

## Build and start

~~~bash
docker compose up --build
~~~

Open:

- Streamlit: http://localhost:8501
- FastAPI health: http://localhost:8000/healthz

Stop without deleting persisted data:

~~~bash
docker compose down
~~~

## Persistence and health

Compose mounts the named volume recallx-data at /app/data. The backend database path is /app/data/recallx.db. The volume survives container recreation.

The Compose healthcheck sends an HTTP request to /healthz. The endpoint reports database state and whether Groq/Hindsight configuration values are present. It does not issue provider API calls. The container healthcheck checks that the HTTP request succeeds; inspect the JSON body and run a real provider operation to verify external connectivity.

To intentionally delete the local database volume and all its application records:

~~~bash
docker compose down -v
~~~

This is destructive. Do not use it as a routine restart command.

## Single-replica limitation

Investigation jobs are held in process-local memory and executed by an in-process thread pool. A backend restart loses job polling records, and separate backend replicas do not share job state. SQLite is a single-node database, not a multi-replica shared datastore.

Before horizontal scaling, replace the process-local job registry with durable shared job storage/queueing and move application persistence to a database designed for the chosen deployment topology.

## Operational security

- Put secrets in the backend environment and use protected secret storage in a managed deployment.
- Enable the optional shared token only as an additional API gate; it is not user authentication or per-user authorization.
- Terminate TLS at a trusted reverse proxy/load balancer in a public deployment. The checked-in Compose setup is a local development/demo topology.
- Use synthetic data for demonstrations.
- Keep a backup process for the SQLite volume before maintenance or migrations.

## Troubleshooting

### Frontend cannot reach backend

Within Compose, use http://backend:8000 from the frontend container. localhost inside the frontend container refers to the frontend container itself.

### Backend container does not start

Check its logs for missing GROQ_API_KEY or invalid backend configuration. Verify that .env.backend exists and the required values are set.

### Healthcheck passes but an AI call fails

The healthcheck verifies HTTP access to /healthz, not provider connectivity. Check Groq credentials/quota and Hindsight configuration/reachability separately.

### Data appears empty after recreating containers

Confirm the recallx-data named volume is attached. A new volume is empty. Do not run docker compose down -v unless resetting data is intended.

### Shared-token requests return 401

Make sure RECALLX_SHARED_ACCESS_TOKEN has identical values in backend and frontend environments. Restart both containers after changing it.
