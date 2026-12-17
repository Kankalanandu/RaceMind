# Security Validation Report — RaceMind (Phase 19)

**Date**: 2026-12-17  
**Scope**: Staging deployment configuration, authentication, RBAC, headers, containers, and dependency hygiene.

## 1. Security Controls Matrix

| Control | Status | Verification Evidence |
|---|---|---|
| JWT signing & decoding (`python-jose`) | **VERIFIED** | Removed stray `import jwt` (`PyJWT`) from `apps/api/src/live/ws_endpoint.py`; all REST & WS auth uses `python-jose`. |
| Password hashing (`bcrypt`) | **VERIFIED** | `passlib[bcrypt]` + `bcrypt==3.2.2` verified across auth tests & live staging login/register. |
| RBAC enforcement (server-side) | **VERIFIED** | `/api/v1/admin/overview` returned `401` unauthenticated, `403` for non-superuser (`user_e2e`), `200` for superuser (`admin@racemind.com`). |
| Staging secret enforcement | **VERIFIED** | Added `@model_validator` in `AppSettings` rejecting default `SECRET_KEY` or `POSTGRES_PASSWORD` in `staging`/`production`; verified `AppSettings()` raises `ValidationError` when `ENVIRONMENT=staging` lacks overrides. |
| Debug/OpenAPI docs disabled in staging | **VERIFIED** | `/api/v1/docs` returned `404` when `ENVIRONMENT=staging` & `DEBUG=false`. |
| TrustedHostMiddleware & CORS | **VERIFIED** | `TrustedHostMiddleware` active when `TRUSTED_HOSTS != ["*"]`; Compose restricts CORS to `http://localhost:8080` & `http://127.0.0.1:8080`. |
| Security HTTP headers | **VERIFIED** | Verified `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`, `Referrer-Policy: strict-origin-when-cross-origin` on both FastAPI and Nginx. |
| Non-root containers | **VERIFIED** | `docker compose exec api id` -> `uid=999(racemind)`; `docker compose exec web id` -> `uid=101(nginx)`. |
| PostgreSQL network isolation | **VERIFIED** | `db` has no host port bindings in `docker-compose.yml`; reachable only on `racemind_internal`. |
| Secret scan (`apps/`, `packages/`, `infrastructure/`) | **VERIFIED** | Zero committed API keys, private keys, or hardcoded Compose secrets (`docker-compose.yml` uses `${POSTGRES_PASSWORD:?}` & `${SECRET_KEY:?}`). |
| Frontend dependency audit (`npm audit`) | **VERIFIED** | Patched 3 high-severity advisories (`follow-redirects`, `react-router`, `react-router-dom`) via `npm audit fix`; `npm audit` and `npm audit --omit=dev` both report `0 vulnerabilities`. |
| Python vulnerability scan (`pip-audit`) | **NOT TESTED** | `pip-audit` is not installed in `apps/api/venv` (manual version inspection only). |
| Frontend token storage model | **KNOWN LIMITATION** | JWT stored in `localStorage` (standard SPA bearer model; requires strict XSS hygiene and short token TTL in production). |
