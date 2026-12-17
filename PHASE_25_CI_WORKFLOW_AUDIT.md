# RaceMind — Phase 25 CI Workflow Audit ([`.github/workflows/ci.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.github/workflows/ci.yml))

**Date:** 2026-12-17  
**Audited Revision:** `f78eb30` (`196` lines; identical workflow introduced on `9542720`)  
**Remote Workflow Status:** Not yet present or executed on `Kankalanandu/RaceMind` (`total_count: 0`)

---

## 1. Trigger & Coverage Verification

| Requirement | Workflow Implementation | Audit Result |
|---|---|---|
| **Triggers (`on:`)** | `push` & `pull_request` on `[master, main, 'release/**', 'security/**']`, plus `workflow_dispatch` | **PASS** — Pushing `release/v1.0.0-prep` triggers `push`; PRs against `main`/`master` trigger `pull_request`. |
| **PostgreSQL Test Service** | `services.postgres`: `postgres:16-alpine` with `pg_isready` healthcheck (`5s` interval, `10` retries) | **PASS** — Healthy before Alembic/pytest run. |
| **Backend Lint, Deps & Migrations** | `pip-audit --desc --skip-editable`, `ruff check src tests`, `alembic upgrade head && alembic check` | **PASS** — Matches verified local commands. |
| **Backend Tests (SQLite + PostgreSQL)** | `pytest tests/ --tb=short -q` for `ENVIRONMENT=test` (SQLite) and `TEST_DATABASE_URL` (`PostgreSQL 16`) | **PASS** — Tests both dialects independently. |
| **Frontend Checks** | `node: '24'`, `npm ci` (`apps/web/package-lock.json` present), `npm audit --audit-level=high`, `npm run lint`, `npm run build` | **PASS** — Covers audit, Oxlint, TypeScript (`tsc -b`), and Vite build. |
| **Docker Compose & Image Builds** | Validates `docker-compose.yml` & `docker-compose.production.yml` (`config --quiet`), builds `racemind-api:ci` and `racemind-web:ci` | **PASS** — Uses non-secret CI placeholders. |
| **Trivy Container Scans** | `aquasecurity/trivy-action@0.35.0` failing on `CRITICAL` (`exit-code: '1'`) for API & Web; advisory `CRITICAL,HIGH` log (`exit-code: '0'`) for `postgres:16-alpine` | **PASS** — Aligns with Phase 22–24A policy (`web`: `0`, `api`: `0 CRIT`). |
| **Repository Secret Scan** | `grep -rnE "(SECRET_KEY|POSTGRES_PASSWORD|private_key)\s*="` across `apps/`, `packages/`, `infrastructure/` | **PASS** — Verified `0` matches across tracked repository files. |
| **Playwright E2E** | `e2e` (`needs: [docker]`): starts staging Compose `--wait`, seeds disposable CI users & F1 championship, runs `npx playwright test`, always runs `docker compose down -v` | **PASS** — `PLAYWRIGHT_BASE_URL: http://127.0.0.1:8080` matches `CORS_ORIGINS`/`TRUSTED_HOSTS` defaults. |

---

## 2. Safety, Credentials & Least-Privilege Assessment

- **Secrets / Credentials:** Zero real or production credentials exist in `.github/workflows/ci.yml`; only clearly labeled CI-only placeholders (`ci_test_password`, `ci_placeholder_password`, `ci-ephemeral-hmac-sha256-secret-key-minimum-32-bytes-long`, `StagingAdminE2E!123`, `StagingUserE2E!123`) are used inside ephemeral GitHub-hosted runner VMs.
- **No Unauthorized Publish / Tag / Deploy Actions:** Zero `docker push`, `gh release`, `git tag`, `git push`, or cloud deployment actions exist anywhere in the workflow.
- **Advisory Best-Practice Observation (Non-Blocking):** Top-level `permissions: contents: read` is not explicitly declared in `ci.yml`. Because the workflow performs no write operations (`GITHUB_TOKEN` is only read during `actions/checkout@v4`), adding `permissions: contents: read` is recommended as a low-risk hardening follow-up when convenient (and does not block remote CI execution).

**Audit Verdict:** CI workflow is **safe and ready** to validate `release/v1.0.0-prep` upon owner authorization.
