# RaceMind — Phase 23 Release Candidate Validation Report

**Date:** 2026-12-17  
**Validated Code Revision:** `security/v1.0.0-remediation` @ `2c7f40e` (strict fast-forward descendant of `release/v1.0.0-prep` @ `a6c68ef`; `merge-tree` verified 0 conflicts; **not yet merged** pending explicit owner authorization)  
**Preserved Baseline Tag:** `v1.0.0-rc1` (`cf5974e`)

---

## 1. Comprehensive Validation Ledger

| Domain | Check Scope | Classification | Direct Observed Evidence |
|---|---|---|---|
| **Branch Integration Readiness** | `release/v1.0.0-prep` (`a6c68ef`) + `security/v1.0.0-remediation` (`2c7f40e`) | **VERIFIED (Merge Held Pending Approval)** | `git merge-base` = `a6c68ef`; `git merge-tree --write-tree` succeeded cleanly (`c55903e9...`, 0 conflicts). Held unmerged awaiting owner authorization (`OWNER_RELEASE_APPROVAL_REGISTER.md` #2). |
| **Backend Pytest & Ruff (Phase 23 Re-Run)** | Full `tests/` suite (SQLite, `PyJWT`, OpenF1, WS, ML, Sim, RBAC, Analytics) | **VERIFIED** | `ruff check src tests` -> `All checks passed!`; `pytest tests/ --tb=short -q` -> **`112 passed, 2 warnings in 14.48s`**. |
| **PostgreSQL `16.16` Suite & Migrations** | `tests/` + Alembic lifecycle + `pg_dump`/`pg_restore` against `postgres:16-alpine` (executed against identical `2c7f40e` code) | **VERIFIED** | `pytest tests/` -> **`112 passed in 17.80s`**; `alembic upgrade head -> check -> downgrade base -> upgrade head -> check` (`28` tables, zero drift); `pg_restore` verified (`RESTORED_CHAMPIONSHIP_ROWS: 1`). |
| **Frontend Lint & Production Build (Phase 23 Re-Run)** | Oxlint, TypeScript (`tsc -b`), Vite 8 bundle | **VERIFIED** | `oxlint`: `0 errors`, `16 warnings` (`42 files`); `npm run build`: `✓ built in 489ms` (`0` TS/Vite errors). |
| **Browser E2E (Playwright)** | Unauthenticated redirect, login errors, RBAC admin block, Demo ingestion & provenance (executed against rebuilt `2c7f40e` containers) | **VERIFIED** | `npx playwright test` -> **`3 passed (14.7s)`** on containerized staging (`http://127.0.0.1:8080`). |
| **Docker Compose & Runtime Telemetry** | `docker-compose.yml` & `docker-compose.production.yml` (`config`, non-root, `--workers 1`, Nginx proxy, WS `101`, failure recovery) | **VERIFIED** | Production Compose check (`2c7f40e` images): `api` `uid=999`, `web` `uid=101`, `/api/v1/ready` `200`, `/api/v1/metrics` `200`, `/api/v1/docs` `404`, `WS /ws/live` `101`; DB & Web-to-API `504`/`502` recovery verified in Phase 20. |
| **Trivy Container Scan (Phase 23 Re-Run)** | `docker-api:latest`, `docker-web:latest`, `postgres:16-alpine` (`Trivy v0.77.0`) | **VERIFIED (Exceptions Documented)** | `docker-web`: **`0`** total vulns; `docker-api`: **`0 CRITICAL`**, `378` total (`62 HIGH`: `57` unfixed Debian `13.8` + `5` upstream SBOM metadata); `postgres:16-alpine`: `69` (`1 CRITICAL`, `30 HIGH` in upstream `gosu` `v1.24.6`). |
| **Dependency & Secret Audits (Phase 23 Re-Run)** | `pip-audit --skip-editable`, `npm audit`, source secret scan | **VERIFIED CLEAN** | `pip-audit`: **`No known vulnerabilities found`**; `npm audit`: **`found 0 vulnerabilities`**; secret scan: `0` hardcoded secrets. |
| **Domain & Provenance Invariants** | `PyJWT` migration, OpenF1 `429`/`503`/timeout, `REAL`/`DEMO`/`STALE`/`UNAVAILABLE`, championship scope, `--workers 1` | **VERIFIED** | Covered by `test_security.py` (`4` new JWT cases), `test_websocket.py`, `test_openf1_reliability.py` (`11/11`), `test_f002_f003.py`, `test_f004_tyre_models.py`, and `apps/api/Dockerfile` `--workers 1`. |
| **Remote GitHub Actions CI** | `.github/workflows/ci.yml` | **BLOCKED — REMOTE CI NOT EXECUTED** | No Git remote configured (`git remote -v` empty). |
