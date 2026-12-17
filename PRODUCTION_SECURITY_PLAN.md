# RaceMind — Production Security & Secret Management Plan (`v1.0.0` Candidate)

**Date:** 2026-12-17  
**Baseline:** [`packages/config/racemind_config/settings.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/packages/config/racemind_config/settings.py), [`apps/api/src/main.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/main.py), [`apps/api/src/core/security.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/core/security.py), [`apps/web/nginx.conf`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/nginx.conf)

---

## 1. Security Controls Verification Matrix

| Control | Current Implementation | Production Status / Action |
|---|---|---|
| **JWT & Cryptographic Secret** | `SECRET_KEY` validated >= 32 bytes & distinct from `_DEV_DEFAULT_SECRET` when `ENVIRONMENT in {"staging", "production"}`. Algorithm locked to symmetric `HS256` (`algorithms=[settings.ALGORITHM]`) across HTTP & WS. | **VERIFIED** — Generate unique 64-byte hex `SECRET_KEY` on target host outside Git. |
| **Password Hashing** | `passlib[bcrypt]` (`bcrypt==3.2.2`, salted bcrypt hashes in `users.hashed_password`). | **VERIFIED** |
| **CORS & Trusted Hosts** | `CORS_ORIGINS` and `TRUSTED_HOSTS` required (`:?`) in [`docker-compose.production.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/infrastructure/docker/docker-compose.production.yml); `TrustedHostMiddleware` enforces non-wildcard hosts. | **VERIFIED** — Set exact production origin/domain (`https://<domain>`). |
| **HTTPS / TLS & Cookies** | JWT is sent via `Authorization: Bearer` header (stored in browser `localStorage`, not auth cookies, so CSRF on session cookies does not apply; strict XSS headers + TLS required). Nginx headers include `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`. | **REQUIRES PROXY SETUP** — Terminate TLS 1.2/1.3 (Let's Encrypt / Managed LB) in front of `127.0.0.1:8080`, add `Strict-Transport-Security` (`HSTS`) header at TLS proxy, and add CSP header at edge/Nginx. |
| **Database Credentials & Isolation** | `POSTGRES_PASSWORD` validated non-default; `db` has zero public host ports in Compose and sits solely on `racemind_internal`. | **VERIFIED** |
| **RBAC & Admin Endpoints** | `/api/v1/admin/*` requires `get_current_superuser` (`401` unauthenticated, `403` non-superuser, tested in pytest, staging scripts, and Playwright E2E). | **VERIFIED** |
| **Debug & Error Leakage Prevention** | `ENVIRONMENT=production` + `DEBUG=false` disables `/docs`, `/redoc`, `/openapi.json` (`404` verified); unhandled exceptions return `{"detail": "Internal Server Error", "request_id": ...}` (`500`). | **VERIFIED** |
| **HTTP Rate Limiting** | **Not implemented inside FastAPI** (`OpenF1Adapter` handles outbound 429; inbound `/api/v1/auth/login` lacks FastAPI rate limiter). | **GAP / ACTION BEFORE PUBLIC LAUNCH** — Configure Nginx or Edge Proxy `limit_req_zone` on `/api/v1/auth/login` & `/api/v1/auth/register` (e.g., `5 req/min` burst `10` per IP) before opening public registration/traffic. |
| **Metrics Endpoint Exposure** | `GET /api/v1/metrics` and `GET /api/v1/live/ws-metrics` currently return runtime counts without auth. | **RECOMMENDATION** — Restrict `/api/v1/metrics` & `/api/v1/live/ws-metrics` at host reverse proxy to localhost/admin IP allowlist (while keeping `/api/v1/ready` & `/api/v1/health` accessible to uptime probes). |
| **Secret Logging Hygiene** | Logs `method`, `path`, `status`, `duration`, `request_id`; OpenF1 retry logs path/status only; DB creds and JWTs never logged (`ws_endpoint` query tokens appear in Nginx access logs if query-param auth is used — noted for future header/post-connect auth preference). | **VERIFIED (with WS query-token logging note)** |

---

## 2. Secret Management Strategy

- **Single-Host / DigitalOcean Droplet Deployment:** Store production `.env` on the server outside the Git working tree (e.g. `/etc/racemind/prod.env` owned by `root:root`, permissions `0600`), referenced at deploy time via `docker compose --env-file /etc/racemind/prod.env -f infrastructure/docker/docker-compose.production.yml`. Rotate `SECRET_KEY` and `POSTGRES_PASSWORD` independently; never check `.env` into VCS or paste secrets into shell history/logs.
- **Cloud-Managed Environments (AWS / GCP / Azure / DO App Platform):** Inject `SECRET_KEY` and `POSTGRES_PASSWORD` directly from AWS Secrets Manager / Parameter Store, GCP Secret Manager, or Azure Key Vault into runtime environment variables.

---

## 3. Accepted Dependency Findings & Safe `python-jose` -> `PyJWT` Roadmap

- **Accepted for `v1.0.0`:**
  - `python-jose==3.5.0` (`CVE-2026-85394` / `PYSEC-2026-4298`) and `ecdsa==0.19.2` (`CVE-2024-23342` / `PYSEC-2026-1325`): no upstream fix available; non-exploitable under RaceMind's fixed `HS256` symmetric signing/verification (`algorithms=[settings.ALGORITHM]`).
  - Container OS packages without upstream Debian/Alpine fixes documented in [`CONTAINER_SECURITY_SCAN_REPORT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/CONTAINER_SECURITY_SCAN_REPORT.md).
- **Post-`v1.0.0` Migration Plan (No Changes in Phase 21):**
  1. Remove `python-jose[cryptography]` from `apps/api/pyproject.toml` and replace with `PyJWT[crypto]>=2.15.0` (which drops unmaintained `ecdsa` and resolves `PYSEC-2026-4298`/`PYSEC-2026-1325` + `PYSEC-2026-4141`/`4183`).
  2. Update `src/core/security.py`, `src/api/deps.py`, and `src/live/ws_endpoint.py` (`jwt.InvalidTokenError` instead of `JWTError`), retaining `algorithms=[settings.ALGORITHM]`.
  3. Run full security & WebSocket regression tests before tagging `v1.1.0`.
