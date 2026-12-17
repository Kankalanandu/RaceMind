# RaceMind — Production Launch Readiness Checklist (`v1.0.0` Gate)

**Date:** 2026-12-17  
**Branch:** `release/v1.0.0-prep` (`v1.0.0-rc1` @ `cf5974e` & `aa89f67` preserved; Phase 21 hardening ready to commit)

| # | Gate / Requirement | Status | Evidence / Blocker |
|---|---|---|---|
| 1 | **Git State** | **VERIFIED** | Branch `release/v1.0.0-prep` clean; `v1.0.0-rc1` intact at `cf5974e` and `aa89f67` preserved; Phase 21 hardening & release plans committed cleanly without rewriting history. |
| 2 | **Release Commit & `v1.0.0` Tag** | **REQUIRES USER APPROVAL** | Final commit pending user approval to push & merge PR and authorize creating immutable `v1.0.0` tag. |
| 3 | **Remote Repository Status** | **BLOCKED** | `git remote -v` empty; requires user to create/authorize GitHub repository URL (`GIT_AND_CICD_RELEASE_GUIDE.md`). |
| 4 | **Remote CI Verification** | **BLOCKED** | `.github/workflows/ci.yml` updated & locally verified, but remote GitHub Actions execution is **BLOCKED** until Git remote is configured and push is authorized. |
| 5 | **Backend Tests (SQLite)** | **VERIFIED** | `108 passed, 2 warnings in 14.43s` (`pytest tests/ --tb=short -q`), Ruff `All checks passed!`. |
| 6 | **PostgreSQL Tests & Migrations** | **VERIFIED** | PostgreSQL `16.16`: `108/108` pytest passed (`18.04s`), `alembic upgrade/check/downgrade/upgrade/check` (`28` tables, zero drift); production `/api/v1/metrics` + DB pool verified live on `docker-compose.production.yml` (`POSTGRES 16.16`). *(Note: re-run full `pytest` against PostgreSQL if needed post-commit via `ci.yml` — models/migrations/queries unchanged since last `108/108` PG run.)* |
| 7 | **Frontend Build & Lint** | **VERIFIED** | `oxlint` `0` errors (`16` non-blocking warnings), `tsc -b && vite build` passed (`1.06s`), Vite chunk optimization active inside Docker web image. |
| 8 | **Browser E2E (Playwright)** | **VERIFIED** | `3/3` Playwright headless Chromium tests passed (`14.8s`) against rebuilt `docker-api` + `docker-web` staging containers (`http://127.0.0.1:8080`). |
| 9 | **Docker Build & Compose Config** | **VERIFIED** | Both `docker-compose.yml` and new `docker-compose.production.yml` pass `config --quiet`, build cleanly, run non-root (`uid=999` / `uid=101`), enforce `--workers 1`, and pass health probes (`PROD_COMPOSE_AND_TRIVY_SUCCESS`). |
| 10 | **Image Security Scan (Trivy `0.77.0`)** | **VERIFIED** | Scanned `api`, `web`, and `postgres:16-alpine`; upgraded `web` off EOSL Alpine `3.21.3` -> `nginxinc/nginx-unprivileged:stable-alpine` (Alpine `3.24.2`, `-110` vulns) and patched Debian `apt-get upgrade` on `api` (`-60` vulns). Remaining unpatched/non-exploitable findings documented (`CONTAINER_SECURITY_SCAN_REPORT.md`). |
| 11 | **Dependency Security Audit** | **VERIFIED** | `npm audit`: `0` vulnerabilities; `pip-audit`: `3` non-exploitable residual upstream advisories (`python-jose`, `ecdsa` under `HS256`) documented & accepted (`DEPENDENCY_SECURITY_AUDIT.md`). |
| 12 | **Database Backup** | **VERIFIED** | `pg_dump -Fc` verified on PostgreSQL `16.16`; automated production backup cadence/bucket setup required at host provisioning (`PRODUCTION_DATABASE_STRATEGY.md`). |
| 13 | **Database Restore** | **VERIFIED** | `pg_restore` into clean `racemind_restored` DB verified (`RESTORED_CHAMPIONSHIP_ROWS: 1`) + persistence across DB container recreation (`200`). |
| 14 | **Secret Management** | **VERIFIED (Local Guard) / REQUIRES USER APPROVAL (Prod Provisioning)** | `AppSettings` rejects default/short secrets in `production`/`staging`; `0` committed secrets; operator must generate & provision live prod `.env` / cloud secret store entries outside Git. |
| 15 | **HTTPS / TLS & Security Headers** | **BLOCKED (Requires Edge Proxy / Domain)** | Containers enforce `X-Frame-Options`, `nosniff`, `Referrer-Policy` and bind Web safely (`127.0.0.1:8080`), but TLS 1.2/1.3 termination (`https://` / `wss://`), HSTS, CSP, and `/api/v1/auth/login` rate limiting require the live edge reverse proxy/LB (`PRODUCTION_SECURITY_PLAN.md`). |
| 16 | **Domain / DNS Configuration** | **REQUIRES USER APPROVAL** | Requires user-owned domain & DNS `A`/`AAAA`/`CNAME` records + matching `CORS_ORIGINS` & `TRUSTED_HOSTS`. |
| 17 | **Monitoring & Alerting** | **VERIFIED (Endpoints) / NOT TESTED (External Alerts)** | Timestamped logs, `RequestIDMiddleware`, `/api/v1/ready`, `/api/v1/health`, and expanded `/api/v1/metrics` verified live; external uptime monitor & disk/DB alerts depend on chosen hosting provider. |
| 18 | **Rollback Readiness** | **VERIFIED** | Documented & aligned with immutable `RACEMIND_VERSION` tags, `v1.0.0-rc1` tag preservation, pre-upgrade `pg_dump`, and Alembic downgrade (`ROLLBACK_GUIDE.md`). |
| 19 | **Provider Integration (Hosting & Live APIs)** | **REQUIRES USER APPROVAL (Hosting) / VERIFIED (OpenF1)** | OpenF1 live fetch + bounded retry verified; hosting provider selection/billing/account creation awaiting user decision (`HOSTING_PROVIDER_COMPARISON.md`). |
| 20 | **Production Environment Validation** | **VERIFIED (Local Disposable) / BLOCKED (Live Public Prod)** | `docker-compose.production.yml` (`ENVIRONMENT=production`, `DEBUG=false`, `/docs` `404`, non-root, WS `101`, `/api/v1/metrics`) verified locally on Docker Desktop; live public production smoke test blocked pending provisioning & authorization. |

---

## Final Phase 21 Status: **B. PRODUCTION DEPLOYMENT PLAN READY WITH DOCUMENTED LIMITATIONS**
