# RaceMind — Phase 24 Remote CI Readiness & Execution Plan

**Date:** 2026-12-17  
**Git Remote (`git remote -v`):** **NONE CONFIGURED**  
**Remote CI Status:** **BLOCKED — REMOTE CI NOT EXECUTED**

---

## 1. Workflow Coverage Verification ([`.github/workflows/ci.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.github/workflows/ci.yml))

Phase 24 added the containerized **`e2e` (`Staging Browser E2E (Playwright)`)** job so the remote CI workflow now covers all **12** required checks end-to-end:

| Required Check | CI Job & Step | Local Reproduction Status |
|---|---|---|
| SQLite Backend Tests | `backend`: `pytest tests/ --tb=short -q` (`ENVIRONMENT=test`) | **VERIFIED** (`112 passed, 14.48s`) |
| PostgreSQL 16 Backend Tests | `backend`: `postgres:16-alpine` + `TEST_DATABASE_URL` `pytest tests/` + `alembic upgrade head && alembic check` | **VERIFIED** (`112 passed, 17.80s` on `2c7f40e`) |
| Ruff | `backend`: `ruff check src tests` | **VERIFIED** (`0` errors) |
| `pip-audit` | `backend`: `pip-audit --desc --skip-editable` | **VERIFIED** (`0` findings) |
| `npm audit` | `frontend`: `npm audit --audit-level=high` | **VERIFIED** (`0` findings) |
| Oxlint | `frontend`: `npm run lint` | **VERIFIED** (`0` errors, `16` advisories) |
| TypeScript (`tsc -b`) & Vite Prod Build | `frontend`: `npm run build` (`tsc -b && vite build`) | **VERIFIED** (`✓ built in 489ms`) |
| Docker Compose Validation | `docker`: `docker compose config --quiet` (staging) & `docker compose -f docker-compose.production.yml config --quiet` | **VERIFIED** |
| Docker Image Builds | `docker`: `docker build` API & Web Dockerfiles | **VERIFIED** |
| Trivy Container Scans | `docker`: `aquasecurity/trivy-action@0.35.0` (`exit-code: '1'`, `severity: CRITICAL` on `api` & `web`; advisory `CRITICAL,HIGH` log on `postgres:16-alpine`) | **VERIFIED** (`web: 0 total`, `api: 0 CRITICAL`, `postgres: 1 CRIT / 30 HIGH in gosu`) |
| Repository Secret Scanning | `docker`: grep check across `apps/`, `packages/`, `infrastructure/` | **VERIFIED** (`0` hardcoded secrets) |
| Playwright E2E | `e2e` (`needs: [docker]`): `docker compose up -d --build --wait`, seed disposable E2E data, `npx playwright test`, `docker compose down -v` | **VERIFIED LOCALLY** (`3/3 passed, 14.7s` on `2c7f40e`) |

---

## 2. Post-Authorization Execution Runbook

Once owner supplies the empty GitHub repository URL (`APR-03`), authorizes `git remote add` (`APR-04`), and authorizes `git push` (`APR-05`):

1. Configure remote without embedding tokens in URLs (`git remote add origin <AUTHORIZED_URL>`).
2. Verify remote identity (`git remote -v` & `git ls-remote origin`).
3. Push approved branches (`git push -u origin master`, `git push -u origin release/v1.0.0-prep`, and `git push origin v1.0.0-rc1` — never `--force`).
4. Trigger/observe `.github/workflows/ci.yml` on GitHub Actions (`push` / `workflow_dispatch`).
5. Record the exact GitHub Actions workflow run URL/ID and verified commit SHA in an updated CI verification report.
6. Verify every job (`backend`, `frontend`, `docker`, `e2e`) finishes green on GitHub Actions before approving `v1.0.0` tagging.

> **Governance Reminder:** Local execution proves code readiness only; **remote CI cannot be marked PASSED until GitHub Actions executes and completes cleanly.**
