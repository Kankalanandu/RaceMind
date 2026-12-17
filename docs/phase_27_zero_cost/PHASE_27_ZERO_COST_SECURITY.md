# RaceMind — Phase 27 Zero-Cost Security Architecture & Limitations

**Date:** 2026-12-17  
**Baseline:** [`release/v1.0.0-prep`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/PHASE_26_PRODUCTION_SECURITY_READINESS.md) (`dcb0df1`)

---

## 1. Zero-Cost Security Controls Already Active

| Security Control | Verification Basis |
|---|---|
| **JWT Signing & Claim Enforcement** | `PyJWT 2.15.1` (`HS256` explicit `algorithms=[settings.ALGORITHM]`, required `exp` + `sub`); `python-jose`/`ecdsa`/`rsa` uninstalled. |
| **Cryptographic Secret Guardrails** | `settings.py` rejects `_DEV_DEFAULT_SECRET` and `<32`-byte keys, and rejects default DB password in `staging`/`production`. |
| **Password Hashing** | Salted `bcrypt==3.2.2` via `passlib[bcrypt]`. |
| **RBAC & Auth Enforcement** | `/api/v1/admin/*` protected by `get_current_superuser` (`401`/`403`); WebSocket `/ws/live` verifies JWT at handshake (`?token=`) or first auth frame. |
| **Container Isolation & Non-Root** | `api` runs as `racemind` (`uid=999`, `/sbin/nologin`); `web` runs as `nginx` (`uid=101`) on `8080`; `db` on private `racemind_internal` bridge (`5432` unpublished). |
| **Debug & Error Redaction** | `ENVIRONMENT=production` + `DEBUG=false` disables `/docs`, `/redoc`, `/openapi.json` (`404`); `500` errors omit tracebacks cleanly. |
| **Tracked Secret & Dependency Hygiene** | `0` hardcoded secrets in Git; `pip-audit --skip-editable = 0`, `npm audit = 0`, Trivy `web = 0`, Trivy `api = 0 CRITICAL`. |

---

## 2. Security Gaps & Free-Provider Limitations

1. **No Public-Origin Inbound Auth Rate Limiting in FastAPI (Gap before any Public Deployment):**
   - Local Compose binds `127.0.0.1:8080` only. Before any public free-tier exposure (Architecture B), rate limiting on `/api/v1/auth/login` and `/api/v1/auth/register` must be added (e.g., open-source `slowapi` / in-memory token bucket for single-worker FastAPI OR free Cloudflare WAF rate-limit rule if proxied).
2. **Unauthenticated `/api/v1/metrics` & `/api/v1/live/ws-metrics` Endpoints:**
   - Safe on `127.0.0.1` locally; **must** be restricted or admin-gated before exposing backend publicly (`Render Free`), because Render exposes all container routes publicly on `*.onrender.com` without an external Nginx front proxy!
3. **WS Token in URL Query String (`?token=`):**
   - Works cleanly, but proxy HTTP access logs record URL paths; prefer post-connect `{ "type": "auth", "token": ... }` frame (already supported by `apps/api/src/live/ws_endpoint.py` and tested in `test_ws_post_connection_authentication`!).
4. **Render Free & Neon Free Security Trade-Offs (if Architecture B is later authorized):**
   - **Render Free:** Multi-tenant free container with shared egress IP, no private VPC link to Neon Free (`traffic relies on SSL TLS over public internet`), public `*.onrender.com` endpoint exposed directly without custom Nginx IP allowlisting.
   - **Accepted Container Findings (`APR-01`):** `57` unfixed Debian `13.8` `HIGH` + `5` `python:3.13-slim` SBOM `HIGH` entries on `racemind-api`, and `CVE-2025-68121` (`CRITICAL`) + `30` `HIGH` `gosu` entries on local `postgres:16-alpine` remain accepted residual risk until upstream fixes arrive.
5. **Backups Must Never Be Committed or Exposed Unencrypted:**
   - `.dump` files contain hashed passwords (`users`) and operational data — keep outside Git and encrypt any secondary archive copies.
