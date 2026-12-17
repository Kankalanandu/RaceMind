# RaceMind — Phase 24A Post-Merge Validation Report

**Date:** 2026-12-17  
**Branch:** `release/v1.0.0-prep`  
**Validated Merged Code Commit SHA:** `95427208f2cd75bd0500ede60f557c0a5ad34df9`  
**Tooling Versions Verified:** Python `3.13.7`, Ruff `0.16.8`, Pytest `9.1.1`, `pip-audit 2.10.1`, Node.js `v24.13.1`, npm `11.8.0`, Docker `29.10.2`, Docker Compose `v5.8.1`, Trivy `0.77.0`

---

## 1. Backend Validation

| Check | Command | Result & Metrics | Warnings / Notes |
|---|---|---|---|
| **Ruff Lint** | `.\venv\Scripts\ruff.exe check src tests` | **PASSED** (`All checks passed!`, exit `0`) | `0` warnings / `0` errors |
| **`pip-audit`** | `.\venv\Scripts\pip-audit.exe --skip-editable` | **PASSED** (`No known vulnerabilities found`, exit `0`) | Skips editable local monorepo packages (`racemind-api`, `racemind-config`, `racemind-schemas`) |
| **Full Pytest (SQLite)** | `pytest tests/ --tb=short -q` (`ENVIRONMENT=test`) | **PASSED** (`112 passed, 2 warnings in 14.75s`, exit `0`) | 2 upstream Starlette/AnyIO deprecation warnings in `testclient.py` |
| **Auth, Security & WebSocket Suite** | `pytest tests/security/test_security.py tests/live/test_websocket.py tests/api/v1/test_auth.py -v` | **PASSED** (`24 passed, 2 warnings in 3.36s`, exit `0`) | Covers `PyJWT` HS256 allowlist, `alg=none`/`RS256`/`HS512` rejection, required `sub`/`exp`, RBAC, WS auth & broadcast |
| **Full Pytest (PostgreSQL 16)** | `pytest tests/ --tb=short -q` (`TEST_DATABASE_URL` -> `postgres:16-alpine`) | **PASSED** (`112 passed, 2 warnings in 18.98s`, exit `0`) | Same 2 Starlette/AnyIO `testclient.py` warnings |

---

## 2. Frontend Validation

| Check | Command | Result & Metrics | Warnings / Notes |
|---|---|---|---|
| **`npm audit`** | `npm audit` (in `apps/web`) | **PASSED** (`found 0 vulnerabilities`, exit `0`) | `0` production or dev advisories |
| **Oxlint** | `npm run lint` | **PASSED** (`0 errors, 16 warnings` across `42` files in `60ms`, exit `0`) | `16` non-blocking React Compiler / Fast Refresh hook advisories |
| **TypeScript & Vite Build** | `npm run build` (`tsc -b && vite build`) | **PASSED** (`✓ 1972 modules transformed`, `✓ built in 924ms`, exit `0`) | Zero TS or bundler errors |
| **Playwright E2E (Containerized Staging)** | `npx playwright test` (`PLAYWRIGHT_BASE_URL=http://127.0.0.1:8080`) | **PASSED** (`3 passed (15.1s)`, exit `0`) | Verified login redirect/errors, non-admin RBAC restriction & provenance labels, admin demo ingestion |

---

## 3. Database Validation (`postgres:16-alpine`)

| Check | Command / Scope | Result & Metrics | Notes |
|---|---|---|---|
| **Alembic Full Lifecycle** | `alembic upgrade head` -> `check` -> `downgrade base` -> `upgrade head` -> `check` | **PASSED** (exits `0, 0, 0, 0, 0`; `No new upgrade operations detected.`) | `0` schema drift across all 8 revisions through `7afefdf6c436` (`multi_championship`) |
| **Schema Inspection** | `SELECT count(*) FROM information_schema.tables WHERE table_schema='public';` | **PASSED** (`28` tables created cleanly) | Includes `alembic_version` and full canonical domain tables (`championships`, `sessions`, `laps`, `telemetry`, etc.) |
| **Backup & Restore** | `pg_dump -Fc` -> `CREATE DATABASE racemind_restored` -> `pg_restore` | **PASSED** (`PG_RESTORED_CHAMPIONSHIPS: 1`) | Note: initial `psql` unix-socket check prior to Alembic hit entrypoint `initdb` timing before TCP; Alembic/psycopg2/`pg_dump`/`pg_restore` all executed cleanly against TCP `127.0.0.1:15432` |

---

## 4. Docker & Production Compose Runtime Validation

| Check | Command / Probe | Result & Metrics |
|---|---|---|
| **Compose Syntax** | `docker compose config --quiet` & `docker compose -f docker-compose.production.yml config --quiet` | **PASSED** (both exit `0`) |
| **Built Production Images** | `docker compose -f docker-compose.production.yml build` | `racemind/racemind-api:stage-test` (`761MB`) & `racemind/racemind-web:stage-test` (`107MB`) |
| **Non-Root Execution** | `docker inspect` & live `id` inside containers | `api`: `USER=racemind` (`uid=999(racemind)`), `web`: `USER=101` (`uid=101(nginx)`) |
| **API Single-Worker Constraint** | `docker inspect` CMD & live `/proc/[0-9]*/cmdline` inside running `api` container | `--workers 1`; exactly `1` live `uvicorn` process running inside container |
| **Health, Readiness & Metrics** | Live HTTP probes against `http://127.0.0.1:8080` (Production Compose) | `/api/v1/ready` -> `200`, `/` -> `200`, `/api/v1/health` -> `200` (`environment: production`), `/api/v1/metrics` -> `200` (`dialect: postgresql`, `avg_latency_ms: 82.99`), `/api/v1/docs` -> `404` |
| **Auth, RBAC & WebSocket** | `docker_stage_check.py phase1` on live Production Compose stack | Register `200`, Login `200`, Non-admin `/api/v1/admin/overview` -> `403`, Unauthenticated -> `401`, `WS /ws/live` handshake -> `connection_status` -> `ping`/`pong` (`successful_connections: 1`) |

---

## 5. Security Validation

| Check | Target / Tool | Result & Findings Summary |
|---|---|---|
| **Git-Tracked Secret Scan** | `git grep` across `apps/`, `packages/`, `infrastructure/` | **PASSED** (`0` hardcoded secrets tracked in Git; local `apps/api/.env` confirmed `.gitignore`d at `.gitignore:19`) |
| **Trivy Web Image** | `racemind/racemind-web:stage-test` (`alpine 3.23.5`, Trivy `0.77.0 --skip-db-update`) | **PASSED CLEAN**: `0` total vulnerabilities across all severities |
| **Trivy Backend API Image** | `racemind/racemind-api:stage-test` (`debian 13.8`, Trivy `0.77.0 --skip-db-update`) | `378` total (`0 CRITICAL`, `62 HIGH`, `125 MEDIUM`, `166 LOW`, `25 UNKNOWN` — same `57` unfixed Debian `13.8` + `5` upstream base SBOM metadata `HIGH`; owner exception **`APPROVED`** in `APR-01`) |
| **Trivy PostgreSQL Image** | `postgres:16-alpine` (`alpine 3.25.1`, Trivy `0.77.0 --skip-db-update`) | `69` total (`1 CRITICAL`, `30 HIGH`, `34 MEDIUM`, `4 LOW` — upstream `gosu` `v1.24.6`; owner exception **`APPROVED`** in `APR-01` if self-hosted, removed if Managed PG chosen under `APR-08`) |
| **Remote GitHub Actions CI** | `.github/workflows/ci.yml` | **`NOT RUN` (`BLOCKED — NO REMOTE OR PUSH AUTHORIZATION`)** |
