# RaceMind — Git Remote & CI/CD Release Guide (`v1.0.0` Candidate)

**Date:** 2026-12-17  
**Current Branch:** `release/v1.0.0-prep` (`aa89f67` + Phase 21 docs/hardening pending commit)  
**Preserved Tag:** `v1.0.0-rc1` (`cf5974e`)  
**Git Remote Status:** **NONE CONFIGURED** (`git remote -v` empty)  
**Remote CI Status:** **NOT EXECUTED (Blocked until user creates remote repo and authorizes push)**

---

## 1. Repository Integration Plan (When Authorized)

1. Create a private or organization GitHub repository (do **not** initialize with a README/license so commit history starting from `cf5974e` stays intact).
2. Add remote and verify URL:
   ```bash
   git remote add origin <AUTHORIZED_GITHUB_REPO_URL>
   git remote -v
   ```
3. Push branches and preserved candidate tag cleanly (never force-push):
   ```bash
   git push -u origin master
   git push -u origin release/v1.0.0-prep
   git push origin v1.0.0-rc1
   ```
4. Merge `release/v1.0.0-prep` into `master` via Pull Request after all GitHub Actions checks turn green on the remote runner.

---

## 2. Recommended GitHub Branch Protection Rules (`master` / `main`)

Configure branch protection on `master` (and `release/*` during release windows):
- **Require pull request before merging** (`>= 1` approving review).
- **Dismiss stale pull request approvals when new commits are pushed**.
- **Require status checks to pass before merging** (strict up-to-date branch required):
  - `Backend Lint, Migrations & Tests (PostgreSQL)`
  - `Frontend Lint, TypeCheck & Build`
  - `Docker Compose & Image Build Verification`
- **Block force pushes** and **block branch deletions**.
- **Restrict tag creation / deletion** matching `v*` to release maintainers only (never overwrite existing tags like `v1.0.0-rc1`).

---

## 3. CI/CD Workflow Structure ([`.github/workflows/ci.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.github/workflows/ci.yml))

Updated locally in Phase 21 to verify:
- **Triggers:** `push` and `pull_request` on `[master, main, release/**]`, plus `workflow_dispatch`.
- **Job 1 (`backend`):** Python `3.13` + `postgres:16-alpine` service (`pg_isready` healthy), installs `packages/config`, `packages/schemas`, and `apps/api[dev]`, runs `ruff check src tests`, runs `alembic upgrade head && alembic check` against PostgreSQL `16`, and executes **both** SQLite and PostgreSQL `16` (`TEST_DATABASE_URL`) `pytest tests/ --tb=short -q`.
- **Job 2 (`frontend`):** Node `24` with npm cache, `npm ci`, `npm audit --audit-level=high`, `npm run lint` (`oxlint`), and `npm run build` (`tsc -b && vite build`).
- **Job 3 (`docker`):** Depends on `[backend, frontend]`; runs `docker compose config --quiet` on **both** `docker-compose.yml` (staging) and `docker-compose.production.yml` (production), then builds `apps/api/Dockerfile` and `apps/web/Dockerfile`.

**Recommended Post-Push Additions (Once Remote Registry / CI Exists):**
- Add Trivy container scan (`aquasecurity/trivy-action` failing on `CRITICAL` fixable OS packages) inside `docker` job.
- Add release-tag publish workflow triggering only on `v*` tags to push immutable tagged images to GHCR (`ghcr.io/<org>/racemind-api:<tag>` and `sha-<shortsha>`) rather than building on production hosts.

---

## 4. Secret Management & Release Tagging Policy

- **CI Secrets:** Never store real `POSTGRES_PASSWORD` or `SECRET_KEY` values in `.github/workflows/*.yml`. CI uses clearly labeled ephemeral test values (`ci_test_password`, `ci-ephemeral-hmac-sha256-secret-key-...`) only against disposable runner services. Deployment credentials must live in GitHub Environments (`production`) with required reviewers.
- **Image Tagging Policy:** Tag production images with exact immutable version + Git SHA (`v1.0.0` / `git rev-parse --short HEAD`), and pin `RACEMIND_VERSION` in `docker-compose.production.yml`. Never deploy using unversioned `latest` alone.
- **Git Tagging Policy:** Keep `v1.0.0-rc1` (`cf5974e`) permanently immutable. Create annotated `v1.0.0` tag on the verified release commit only after explicit user authorization.
