# RaceMind — Phase 28 Security Hardening Report

**Purpose:** Document and verify all Phase 28 application, transport, database SSL, WebSocket, RBAC, and container security controls.  
**Verified Current State:** Implemented locally on `release/v1.0.0-prep` (uncommitted); zero real secrets committed or exposed.

---

## 1. Security Controls Implemented & Tested

| Control | Implementation Details | Test & Verification Evidence | Limitations |
|---|---|---|---|
| **Auth Rate Limiting** | [`InMemorySlidingWindowLimiter`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/core/rate_limit.py) attached to `/api/v1/auth/login` (`10/60s`) & `/register` (`5/60s`) per IP (`X-Forwarded-For` first hop fallback). Returns HTTP `429` + `Retry-After`. | `test_auth_rate_limiting_login_and_register` passed (normal calls `200`, excess `429` + `Retry-After >= 1`). | Process-local memory only; resets upon Render Free container sleep/restart (not distributed across multiple instances). |
| **Metrics RBAC Protection** | [`get_metrics`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/main.py) & [`get_live_ws_metrics`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/api/v1/endpoints/live.py) enforce `Depends(get_current_superuser)`; `/api/v1/health` & `/api/v1/ready` stay unauthenticated for probes. | `test_metrics_endpoints_rbac_protection` & live Production Compose probe (`METRICS_AND_ADMIN_RBAC_VERIFIED: 401/403`, admin `200`). | None for single-admin operational model. |
| **Secure WebSocket Handshake** | [`ws_endpoint.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/ws_endpoint.py) rejects `?token=` URL queries (`1008`), validates JWT via post-connect `authenticate` frame (`PyJWT` `HS256`, `exp`+`sub`), blocks unauthenticated `subscribe`/`request_snapshot`. | `test_websocket.py` + `useLiveRaceStream.ts` + Playwright (`wsUrl` never contains `token=`) + live Compose check (`WS_QUERY_TOKEN_REJECTED: True`, `WS_AUTH_ACK: authenticated`). | Legacy external clients passing `?token=` are intentionally rejected. |
| **Remote DB SSL Enforcement** | [`normalize_postgres_url`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/packages/config/racemind_config/settings.py) rejects `sslmode=disable/allow/prefer` on non-local DB hosts and auto-sets `sslmode=require` without printing passwords. | `test_database_url_portability_and_remote_ssl_enforcement` passed. | Requires provider TLS CA validation (`verify-full` optional override via `POSTGRES_SSLMODE`). |
| **Frontend HTTPS & Secret Safety** | [`env.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/lib/env.ts) blocks insecure `http://` API / `ws://` WS targets from HTTPS origins; zero secrets prefixed with `VITE_`. | `apps/web/tests/env.test.ts` (`4/4` passed). | Browser `localStorage` stores JWT Bearer token; strict XSS headers (`X-Content-Type-Options`, `X-Frame-Options`) remain active. |

## 2. Files Changed, Scans & Rollback
- **Files Changed:** `packages/config/racemind_config/settings.py`, `apps/api/src/core/rate_limit.py`, `auth.py`, `main.py`, `live.py`, `ws_endpoint.py`, `apps/web/src/lib/env.ts`, `useLiveRaceStream.ts`, tests.
- **Security Scan Evidence:** `pip-audit --skip-editable`: `0` CVEs; `npm audit`: `0` CVEs; Trivy `0.77.0` rebuilt images: `racemind-web` `0` CVEs, `racemind-api` `0` CRITICAL (`378` total / `62` HIGH accepted under `APR-01`).
- **Rollback & Owner Decisions:** Uncommitted locally (reverted cleanly if needed); owner approval required before commit/push/deploy.
