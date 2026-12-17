# RaceMind — Production Monitoring & Observability Plan (`v1.0.0` Candidate)

**Date:** 2026-12-17  
**Implemented Endpoints & Middleware Reviewed:**
- [`apps/api/src/main.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/main.py) (`/api/v1/health`, `/api/v1/ready`, `/api/v1/metrics`, global exception handler)
- [`apps/api/src/core/middleware.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/core/middleware.py) (`RequestIDMiddleware`)
- [`apps/api/src/api/v1/endpoints/live.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/api/v1/endpoints/live.py) (`/api/v1/live/ws-metrics`)
- [`apps/api/src/api/v1/endpoints/admin.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/api/v1/endpoints/admin.py) (`/api/v1/admin/overview`, `/api/v1/admin/status`)

---

## 1. Current State & Phase 21 Lightweight Improvements

### Already Implemented & Verified
- **Liveness / Deep Health (`GET /api/v1/health`):** Executes `SELECT 1`; returns HTTP `200` with `"status": "ok"` when healthy or `"status": "degraded"` if DB probe fails.
- **Strict Readiness (`GET /api/v1/ready`):** Used by Docker `HEALTHCHECK` (`api`); returns HTTP `200` (`"status": "ready"`) or HTTP `503` (`"status": "not_ready"`) on DB failure.
- **Request Correlation & Access Logs ([`RequestIDMiddleware`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/core/middleware.py)):** Propagates `X-Request-ID`, logs `method`, `path`, `status`, `duration`, and `request_id`, and includes `request_id` in unhandled `500` JSON responses without leaking stack traces.
- **WebSocket Telemetry (`connection_manager.get_metrics()`):** Tracks `total_connections_attempted`, `successful_connections`, `rejected_connections`, `active_connections`, `messages_sent`, `dropped_messages`, `broadcast_count`, `disconnects`, `subscribed_sessions_count`.

### Lightweight Improvements Implemented in Phase 21
1. **Timestamped Structured Logging ([`main.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/main.py)):** Updated `logging.basicConfig` to `%(asctime)s %(levelname)s %(name)s %(message)s` (verified live in container logs: `2026-12-17 09:35:40,118 INFO racemind.api ...`).
2. **Expanded Runtime Telemetry (`GET /api/v1/metrics`):** Added `client_error_count` (`4xx`), `error_rate_pct` (`5xx` rate), `avg_latency_ms`, `max_latency_ms`, and `database_pool` (`dialect`, `size`, `checked_out`, `overflow`), verified live against PostgreSQL `16.16` in `docker-compose.production.yml` (`PROD_METRICS: 200`).
3. **Container Log Rotation & Resource Caps ([`docker-compose.production.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/infrastructure/docker/docker-compose.production.yml)):** Configured `json-file` driver (`max-size: "10m"`, `max-file: "5"`) and explicit `mem_limit`/`cpus` per container to prevent disk exhaustion or runaway OOM.

---

## 2. Signals Monitored & Remaining Production Gaps

| Domain | Mechanism Available Now | Missing / Recommended Before or After Launch |
|---|---|---|
| **API Availability & Latency** | `/api/v1/ready` (`503` on DB down), `/api/v1/metrics` (`avg_latency_ms`, `max_latency_ms`, `error_rate_pct`). | External HTTP uptime monitor polling `https://<domain>/api/v1/ready` every `60s` with alert on `2+` consecutive non-`200` checks (e.g., UptimeRobot / Cloud provider health check — **no heavy Prometheus/Grafana stack required initially**). |
| **Database Health** | `/api/v1/ready` + `database_pool` metrics in `/api/v1/metrics`. | Managed DB provider CPU/disk/connection alerts (`>80%` disk or connection saturation), or `df -h` host disk cron alert for self-hosted Compose. |
| **OpenF1 Ingestion Health** | `IngestionJob` ledger (`status`, `records_processed`, `error_message` on `/api/v1/admin/overview` & `/status`) + `OpenF1Adapter` retry warning logs (`status=429`, `ConnectTimeout`). | Operational cron/alert checking failed ingestion jobs rate; protect `/api/v1/metrics` if internal-only (see [`PRODUCTION_SECURITY_PLAN.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/PRODUCTION_SECURITY_PLAN.md)). |
| **WebSocket Health** | `/api/v1/live/ws-metrics` + `/api/v1/metrics["websocket"]` (`dropped_messages`, `active_connections`, `rejected_connections`). | Alert on sustained spike in `dropped_messages` or `rejected_connections`. |
| **Simulation Execution Failures** | `MonteCarloJob` DB status tracking (`FAILED` + `error_message`) + `logger.exception` in [`monte_carlo_service.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/simulation/monte_carlo_service.py). | Review container logs on `error_count` > 0 (`request_id` correlation). |
| **Resource Consumption** | Docker Compose `mem_limit` / `cpus` (`1g` DB, `1536m` API, `256m` Web) + `docker stats`. | Cloud provider VM CPU (`>85%`) & disk (`>80%`) alerts. |

> **Stack Sizing Decision:** Prometheus + Grafana is **deferred** for `v1.0.0`. For a single-host `v1.0.0` deployment, external `/api/v1/ready` probing + provider host/DB alerts + `docker compose logs` with `json-file` rotation deliver complete visibility without maintaining extra monitoring containers.
