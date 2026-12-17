# RaceMind — Production Architecture Review (`v1.0.0` Candidate)

**Date:** 2026-12-17  
**Baseline:** Branch `release/v1.0.0-prep` (preserving `v1.0.0-rc1` @ `cf5974e` and Phase 20 commit `aa89f67`)  
**Target Release Configuration:** [`infrastructure/docker/docker-compose.production.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/infrastructure/docker/docker-compose.production.yml)

---

## 1. Component-by-Component Production Requirements

| Component | Current Verified Implementation | Production Deployment Requirement |
|---|---|---|
| **React Frontend & Nginx** | React 19 + TypeScript + Vite 8 static bundle served by `nginxinc/nginx-unprivileged:stable-alpine` (`USER 101`, `:8080`, security headers, `/api/` & `/ws/` reverse proxy with `proxy_connect_timeout 5s;`). | Sit behind a TLS-terminating reverse proxy/load balancer forwarding HTTPS/WSS to `127.0.0.1:${WEB_PORT:-8080}`. Zero secrets in client bundle (`VITE_API_URL` defaults to `/api/v1`). |
| **FastAPI Backend** | Python `3.13-slim` non-root `racemind` (`uid=999`), Uvicorn `--workers 1`, `/api/v1` REST + `/ws/live` WebSocket, `ENVIRONMENT=production`, `DEBUG=false` (`/docs`, `/redoc`, `/openapi.json` return `404`). | Must enforce `--workers 1` for `v1.0.0` (single process owns WebSocket connections, sequence bus, and live replay clock). Strict `CORS_ORIGINS` and `TRUSTED_HOSTS` must match production hostname. |
| **PostgreSQL Database** | SQLAlchemy 2.0 (`postgresql+psycopg2://`), `pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_recycle=1800`, 28 Alembic-managed tables verified on `postgres:16-alpine` (`16.16`). | Isolated on private network (`racemind_internal`, no public `:5432`), persistent storage volume or managed PostgreSQL in same region/VPC, automated `pg_dump` / snapshot backups. |
| **WebSocket Live Streaming** | [`LiveConnectionManager`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/connection_manager.py), [`LiveEventBus`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/event_bus.py), bounded 100-msg client queues, JWT auth, ping/pong, client HTTP polling fallback. | Do **not** scale `api` replicas or Uvicorn workers horizontally until shared pub/sub state (Redis) is added post-`v1.0.0`. Upstream proxy must permit HTTP `101 Switching Protocols` and >=3600s WebSocket idle timeout. |
| **OpenF1 Ingestion & Adapters** | [`OpenF1Adapter`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/ingestion/providers/openf1.py) with bounded retries (`max_retries=3`, `429` `Retry-After`, `503`/timeout backoff), `DemoAdapter` provenance-labeled `DEMO`, `F2Adapter`/`WECAdapter` contracts only. | Outbound HTTPS (`443`) egress required from `api` to `https://api.openf1.org/v1`. Provider outages fail safely to `UNAVAILABLE`/`UNKNOWN` without fabricating telemetry. |
| **Authentication & RBAC** | `python-jose` (`HS256` symmetric JWT, `algorithms=[settings.ALGORITHM]`), `passlib[bcrypt]`, server-side superuser checks on `/api/v1/admin/*`, `AppSettings` enforces >=32-byte `SECRET_KEY`. | Provision cryptographic random `SECRET_KEY` and DB credentials via secret store/host `.env` (`0600`); consider reverse-proxy rate limiting on `/api/v1/auth/login`. |
| **ML & Monte Carlo Simulation** | `scikit-learn` / `NumPy` inference with temporal leakage cutoffs; deterministic & background-task Monte Carlo simulations (`fastapi.BackgroundTasks` with PostgreSQL persistence). | Runs in-process inside the single `api` container (`mem_limit: 1536m`, `cpus: 1.5` budgeted in production Compose). |
| **Data Provenance** | Strict separation of observed facts, derived analytics, ML predictions, and simulation results (`source`, `provenance`, `data_quality_status`). | Preserved at API schema and DB schema level across PostgreSQL `16` and React UI badges. |
| **Logs & Metrics** | Timestamped `RequestIDMiddleware` logs (`X-Request-ID`), `/api/v1/health`, `/api/v1/ready`, and `/api/v1/metrics` (`total_requests`, `error_count`, `client_error_count`, `avg_latency_ms`, `max_latency_ms`, `database_pool`, `websocket`). | Container `json-file` log rotation (`10m` x `5`), external uptime scraping on `/api/v1/ready`, host resource monitoring. |
| **Database Backups** | Verified `pg_dump -Fc` and `pg_restore` into clean PostgreSQL `16.16` instance. | Automated daily `pg_dump` to encrypted off-server object storage (or managed DB PITR + snapshots). |

---

## 2. Production Topology Diagram

```mermaid
flowchart LR
    User["User Browser / Mobile"] -->|"HTTPS 443 / WSS"| Edge["Host TLS Reverse Proxy<br/>(Caddy / Cloud LB / Host Nginx)<br/>TLS + Rate Limit + HSTS"]
    Edge -->|"HTTP 127.0.0.1:8080<br/>WS Upgrade"| Web["web container<br/>nginxinc/nginx-unprivileged:stable-alpine<br/>USER 101 | SPA + /api/ + /ws/"]
    Web -->|"HTTP / WS (racemind_internal)<br/>proxy_connect_timeout 5s"| Api["api container (SINGLE WORKER)<br/>FastAPI + Uvicorn --workers 1<br/>USER racemind (uid=999)<br/>ML + Simulation + In-Memory WS"]
    Api -->|"TCP 5432 (racemind_internal)<br/>SQLAlchemy Pool (10+20)"| Db["db / PostgreSQL 16<br/>postgres:16-alpine OR Managed PG<br/>Persistent Volume + Daily pg_dump"]
    Api -->|"Outbound HTTPS 443<br/>Bounded 429/503 Retry"| OpenF1["OpenF1 API (api.openf1.org)"]
```

---

## 3. Deployment Architecture Evaluation

| Option | Fit for RaceMind `v1.0.0` | Pros | Cons / Constraints |
|---|---|---|---|
| **Option 1: Single-Server Docker Compose** (`api` + `web` + `db` container + host TLS proxy) | **Viable (Lowest Cost, Exact Staging Parity)** | Exact 1:1 parity with tested Docker staging & `docker-compose.production.yml`; private bridge network; zero multi-node WS split; ~$6–$24/mo. | Single host point of failure; operator responsible for OS security patches, Docker upgrades, and off-host backup sync. |
| **Option 2: Single Compute VM (`docker-compose` without local `db`) + Managed PostgreSQL** | **RECOMMENDED Initial Production Architecture** | Combines exact `--workers 1` container execution for `web` + `api` with automated DB backups, PITR, encryption at rest, and storage scaling from Managed PostgreSQL. | Slightly higher monthly cost (~$21–$45/mo combined) vs self-hosted `db` container; requires VPC peering/SSL connection string. |
| **Option 3: Managed Container PaaS (e.g., Render / Railway / Cloud Run / ACA)** | **Conditionally Viable** | Zero VM maintenance, managed TLS & Git deploys. | Cloud Run/serverless platforms scale horizontally and kill idle containers (breaking in-memory `--workers 1` WebSocket continuity unless pinned to 1 min-instance with session affinity and long WS timeouts). |
| **Option 4: Split Static Frontend + Separate API Host** | **Not Recommended for `v1.0.0`** | CDN edge caching for static bundle. | Re-introduces cross-origin CORS/WebSocket config complexity that the single-origin Nginx container cleanly eliminates. |
| **Kubernetes (EKS / AKS / GKE)** | **Rejected for `v1.0.0`** | Multi-node orchestration. | Unjustified operational complexity and cost; incompatible with stateful single-worker WebSocket memory without adding Redis first. |

**Recommendation:** Deploy initially using **Option 2 (Single Docker host in Bangalore/Mumbai + Managed PostgreSQL in the same VPC/region)** — or **Option 1 (Single-Server Docker Compose via `docker-compose.production.yml` + off-host daily `pg_dump`)** if strict minimum budget (~$12–$24/mo) is preferred. Keep API strictly at **1 container / 1 worker (`--workers 1`)**.
