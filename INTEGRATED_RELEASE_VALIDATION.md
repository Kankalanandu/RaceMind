# RaceMind — Integrated Release Validation Ledger (`release/v1.0.0-prep`)

**Date:** 2026-12-17  
**Merged Code Revision:** `release/v1.0.0-prep` @ `95427208f2cd75bd0500ede60f557c0a5ad34df9` (fast-forward merged from `security/v1.0.0-remediation`, previously `a6c68ef`; followed by Phase 24A governance documentation)  
**Preserved Baseline Tag:** `v1.0.0-rc1` (`cf5974e62f2c93852d5c94033d0e27df42d724d4`)

---

## 1. Phase 24A Post-Merge Validation Ledger (Executed Against `9542720`)

| Domain | Check Scope | Classification | Direct Observed Evidence |
|---|---|---|---|
| **Fast-Forward Release Integration** | `security/v1.0.0-remediation` (`9542720`) -> `release/v1.0.0-prep` (`a6c68ef`) | **COMPLETED** | Executed `git merge --ff-only security/v1.0.0-remediation`; `0` conflicts; `security/v1.0.0-remediation` intact (`9542720`), `master` & `v1.0.0-rc1` intact (`cf5974e`). |
| **Backend Pytest & Ruff (SQLite)** | `tests/` + `ruff check src tests` (`ENVIRONMENT=test`) | **PASSED** | Ruff: `All checks passed!`; Pytest: **`112 passed, 2 warnings in 14.75s`**; Auth/Security/WS slice: **`24 passed in 3.36s`**. |
| **PostgreSQL 16 Suite, Migrations & Backup** | `postgres:16-alpine` `pytest tests/`, Alembic `upgrade/check/downgrade/upgrade/check`, `pg_dump`/`pg_restore` | **PASSED** | Pytest: **`112 passed, 2 warnings in 18.98s`**; Alembic: exits `0` with `No new upgrade operations detected.` (`28` tables); `pg_restore` verified (`PG_RESTORED_CHAMPIONSHIPS: 1`). |
| **Frontend Lint & Production Build** | Oxlint, TypeScript (`tsc -b`), Vite 8 bundle | **PASSED** | `oxlint`: `0 errors`, `16 warnings` (`42` files in `60ms`); `npm run build`: `✓ built in 924ms` (`1972` modules). |
| **Browser E2E (Playwright)** | Unauthenticated redirect, invalid login, non-admin RBAC block & provenance, admin demo ingestion (`http://127.0.0.1:8080`) | **PASSED** | `npx playwright test` -> **`3 passed (15.1s)`** against containerized staging stack. |
| **Production Compose & Runtime Probes** | `docker-compose.yml` & `docker-compose.production.yml` (`config`, non-root, `--workers 1`, HTTP/WS probes) | **PASSED** | `api` `uid=999(racemind)` (`1` `uvicorn` process, `--workers 1`), `web` `uid=101(nginx)`, `/api/v1/ready` `200`, `/api/v1/health` `200`, `/api/v1/metrics` `200` (`postgresql`), `/api/v1/docs` `404`, RBAC `401`/`403`, `WS /ws/live` `connection_status` + `ping`/`pong`. |
| **Trivy Container Scan (`0.77.0`)** | `racemind-api:stage-test`, `racemind-web:stage-test`, `postgres:16-alpine` | **VERIFIED (`APR-01` APPROVED)** | `web`: **`0`** total vulns; `api`: **`0 CRITICAL`**, `378` total (`62 HIGH`: `57` unfixed Debian `13.8` + `5` base SBOM metadata); `postgres:16-alpine`: `69` (`1 CRIT`, `30 HIGH` in upstream `gosu` `v1.24.6`). Remaining exceptions accepted as residual risk (`APR-01`). |
| **Dependency & Secret Audits** | `pip-audit --skip-editable`, `npm audit`, Git-tracked `git grep` secret scan | **PASSED CLEAN** | `pip-audit`: **`No known vulnerabilities found`** (`0`); `npm audit`: **`found 0 vulnerabilities`** (`0`); tracked secret scan: `0` hardcoded secrets (`.gitignore:19` ignores `.env`). |
| **Remote GitHub Actions CI** | `.github/workflows/ci.yml` | **BLOCKED — NO REMOTE OR PUSH AUTHORIZATION** | `git remote -v` empty; remote runner execution unauthorized (`APR-03`–`APR-05` pending). |
