# Failure & Recovery Validation Report — RaceMind (`v1.0.0-rc1`)

**Date:** 2026-12-17  
**Environment:** Docker Compose Staging Stack (`db` PostgreSQL `16.16-alpine`, `api` FastAPI/Uvicorn `--workers 1`, `web` Nginx Unprivileged `1.27-alpine`)  
**Status:** **VERIFIED**

---

## 1. Failure-Injection & Recovery Matrix

| Scenario | Status | Observed Behavior & Direct Evidence |
|---|---|---|
| **Database Unavailable (`docker compose stop db`)** | **VERIFIED** | `/api/v1/ready` immediately returned HTTP `503` (`{"status": "not_ready", "components": {"api": "healthy", "database": "unhealthy"}}`); `/api/v1/health` returned HTTP `200` with `"status": "degraded"`. No stack trace or credentials exposed in API responses. |
| **Database Recovery (`docker compose start db`)** | **VERIFIED** | SQLAlchemy `pool_pre_ping=True` re-established PostgreSQL connections cleanly without restarting `api`; `/api/v1/ready` returned `200` and login succeeded (`PERSISTENCE_LOGIN_AFTER_DB_RECREATE: 200`). |
| **Database Container Recreation (`--force-recreate db`)** | **VERIFIED** | Named volume `docker_postgres_data` preserved staging user data across `db` container recreation (`PERSISTENCE_LOGIN_AFTER_DB_RECREATE: 200`). |
| **Web-to-API Outage (`docker compose stop api` while `web` remains up)** | **VERIFIED** | Nginx continued serving the React SPA at `GET /` with HTTP `200` (`API_DOWN_WEB_ROOT: 200`). Proxied API routes `/api/v1/health` and `/api/v1/ready` failed fast within Nginx `proxy_connect_timeout 5s;` with HTTP `504` (`upstream timed out`) while the stopped `api` container IP was unreachable, and HTTP `502` (`connect() failed (111: Connection refused)`) while the `api` container was booting prior to Uvicorn binding `:8000`. |
| **API Recovery (`docker compose start api`)** | **VERIFIED** | After `docker compose start api`, `/api/v1/ready` recovered to HTTP `200` (`{"status": "ready", "components": {"api": "healthy", "database": "healthy"}}`), `/api/v1/health` recovered to HTTP `200` (`"status": "ok"`), and authenticated `POST /api/v1/auth/login` returned HTTP `200`. |
| **Provider Unavailable / `429` / `503` / Timeout / `404` & `400` / Invalid Shape** | **VERIFIED** | [`OpenF1Adapter`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/ingestion/providers/openf1.py) honors `Retry-After` on `429` (capped at `30.0s`), uses bounded exponential backoff + jitter on `503` / `TimeoutException` (`max_retries=3`), does not retry `400`/`404`, rejects non-list/malformed payloads with `ValueError`, and never fabricates fallback telemetry (`11/11` tests in [`test_openf1_reliability.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/tests/ingestion/test_openf1_reliability.py) + live probe). |
| **Invalid Credentials & Expired JWT** | **VERIFIED** | Invalid login returns HTTP `401` (with UI error banner); expired/invalid JWTs return HTTP `401` on HTTP routes and close with `WS_1008_POLICY_VIOLATION` on `/ws/live`. |
| **Empty Telemetry / Missing Circuit Length** | **VERIFIED** | `LiveRaceService.get_telemetry_comparison()` returns `status="UNAVAILABLE"`, `provenance="UNKNOWN"`, `samples=[]`. |
| **Invalid Payload & Missing FK Target (`MonteCarlo`)** | **VERIFIED** | Malformed payloads return HTTP `422`; nonexistent `session_id=999999` on `POST /api/v1/simulations/monte-carlo/scenarios` returns HTTP `404`. |
| **WebSocket Disconnect & Fallback** | **VERIFIED** | [`useLiveRaceStream.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/hooks/useLiveRaceStream.ts) transitions to `'POLLING FALLBACK'` (2.5s HTTP polling) on disconnect/error and reconnects with bounded exponential backoff + jitter. |

---

## 2. Backup & Restore Verification (PostgreSQL `16.16`)

Executed against disposable PostgreSQL `16.16-alpine`:

1. **Backup:** `pg_dump -U racemind_stg -Fc -d racemind_mig -f /tmp/racemind_backup.dump`
2. **Restore into fresh database:**
   - `CREATE DATABASE racemind_restored;`
   - `pg_restore -U racemind_stg -d racemind_restored /tmp/racemind_backup.dump`
3. **Verification Result:** **VERIFIED** — Restored database contained intact schema (`28` tables) and inserted `championships` record (`RESTORED_CHAMPIONSHIP_ROWS: 1`).
