# RaceMind — Phase 27 Zero-Cost Final Validation Report

**Date:** 2026-12-17  
**Verified Branch & HEAD:** `release/v1.0.0-prep` @ `dcb0df1aa4457238ebb2ca98bc611cd8a35761dc` (`origin/release/v1.0.0-prep` & `origin/main` @ `bf9fb288306c2a0d47b09f552218f9dedfc28313` preserved untouched; local `v1.0.0-rc1` @ `cf5974e62f2c93852d5c94033d0e27df42d724d4` preserved)  
**Overall Phase 27 Verdict:** **`B. ZERO-COST READY WITH LIMITATIONS`**

---

## 1. Zero-Cost Validation Summary

| Requirement | Verified State |
|---|---|
| Total mandatory monetary spend | **`₹0`** (zero Indian Rupees) |
| Paid cloud server, DB, domain, monitoring, email, payment, or AI API mandatory? | **No** (`0` paid SaaS/billing SDKs in codebase) |
| Cloud accounts or billable resources provisioned? | **None created or enabled** |
| Trial-only services treated as permanently free? | **Rejected** (`Render Free Postgres` 30-day expiry excluded) |
| Services requiring upfront credit card excluded from mandatory paths? | **Yes** (`Cloudflare R2` and `Koyeb` excluded) |
| Local deployment operable end-to-end without external hosting? | **Verified** (`100%` operational via Docker Compose / local PostgreSQL `16.16`) |
| Free public deployment limitations documented honestly? | **Yes** (see Section 3 & [`PHASE_27_FREE_PROVIDER_COMPARISON.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/docs/phase_27_zero_cost/PHASE_27_FREE_PROVIDER_COMPARISON.md)) |

---

## 2. Executed Test & Infrastructure Verification Results (Phase 27 Run)

| Domain | Verification Command / Probe | Observed Result |
|---|---|---|
| **Backend Ruff Lint** | `ruff check src tests` | **PASSED** (`All checks passed!`, exit `0`) |
| **Backend SQLite Pytest** | `pytest tests/ --tb=short -q` (`ENVIRONMENT=test`) | **PASSED** (`112 passed, 2 warnings in 14.28s`, exit `0`) |
| **Backend PostgreSQL `16.16` Pytest** | `pytest tests/ --tb=short -q` against `postgres:16-alpine` | **PASSED** (`112 passed, 2 warnings in 18.00s`, exit `0`) |
| **Python Dependency Audit** | `pip-audit --skip-editable` | **PASSED** (`No known vulnerabilities found`, exit `0`) |
| **Environment Secret Guard** | `AppSettings(ENVIRONMENT='production')` check | **PASSED** (`ValueError: SECRET_KEY must be overridden...`) |
| **Alembic PostgreSQL `16.16` Migrations** | `upgrade head -> check -> downgrade base -> upgrade head -> check` | **PASSED** (exits `0, 0, 0, 0, 0`; `No new upgrade operations detected.`) |
| **Backup & Restore Drill** | `pg_dump -Fc` -> `CREATE DATABASE racemind_restored` -> `pg_restore` | **PASSED** (`PG_RESTORED_CHAMPIONSHIPS: 1`) |
| **Frontend `npm audit`** | `npm audit` | **PASSED** (`found 0 vulnerabilities`, exit `0`) |
| **Frontend Oxlint** | `npm run lint` | **PASSED** (`0 errors, 16 warnings` in `50ms`, exit `0`) |
| **TypeScript & Vite Build** | `npm run build` (`tsc -b && vite build`) | **PASSED** (`✓ 1972 modules transformed`, `✓ built in 905ms`, exit `0`) |
| **Docker Compose Configs** | `docker compose config --quiet` (staging & production) | **PASSED** (both exit `0`) |
| **Container Runtime, Auth, RBAC & WebSocket** | `docker_stage_check.py phase1` on Production Compose | **PASSED** (`/api/v1/ready` `200`, `WEB_ROOT` `200`, `HEALTH` `200`, `REGISTER`/`LOGIN` `200`, `NON_ADMIN_DENY` `403`, `UNAUTH_DENY` `401`, `WS` `connection_status` + `ping`/`pong`) |
| **Local DB Volume Persistence** | `docker compose down` -> `up -d --wait` -> `docker_stage_check.py phase2_after_recreate` | **PASSED** (`PERSISTENCE_P2_EXIT: 0`) |
| **Staging Playwright E2E** | `npx playwright test` (`http://127.0.0.1:8080`) | **PASSED** (`3 passed (15.3s)`, exit `0`) |

---

## 3. Documented Zero-Cost Limitations & Remaining Work

1. **OpenF1 Real-Time Active Session Streaming:** OpenF1 live streaming requires the `€9.90/mo` Sponsor tier; under the `₹0` policy, RaceMind uses OpenF1 free historical data (`2023+`, `<= 3 req/s`, `<= 30 req/min`) plus explicit `DemoAdapter` mode and marks missing live telemetry `UNAVAILABLE`.
2. **Free Public Backend Constraints (`Render Free`):** `512 MB` RAM / `0.1` vCPU / `15 min` idle sleep (`30–60s` cold start) / ephemeral disk. Heavy ML training, large Monte Carlo simulations, and durable WebSockets must remain local (**Architecture A** or **Hybrid Architecture B**).
3. **Free Cloud Database Constraints (`Neon Free` / `Supabase Free`):** `1 GB` / `500 MB` caps, `5 min` auto-suspend (Neon) / `7 day` pause (Supabase), `6h` / `0` built-in restore windows -> local `pg_dump -Fc` rotation remains mandatory.
4. **Pending Owner-Gated Code Portability & Hardening (`DEC-27-02`):** `DATABASE_URL` + `sslmode=require` support (`settings.py`), cross-origin `VITE_API_URL`/`VITE_WS_URL` wiring (`api.ts`, `useLiveRaceStream.ts`), inbound `/api/v1/auth/*` rate limiting, `/api/v1/metrics` admin gating, and `ci.yml` `permissions: contents: read` remain held cleanly in [`PHASE_27_MIGRATION_PLAN.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/docs/phase_27_zero_cost/PHASE_27_MIGRATION_PLAN.md) awaiting explicit owner authorization.
