# RaceMind — Phase 24 Controlled Merge Execution Plan

**Date:** 2026-12-17  
**Target Release Branch:** `release/v1.0.0-prep` (at `a6c68ef`)  
**Source Security Branch:** `security/v1.0.0-remediation` (at `d4cdb94` + Phase 24 governance files)  
**Preserved Candidate Tag:** `v1.0.0-rc1` (points to `cf5974e62f2c93852d5c94033d0e27df42d724d4`)  
**Merge Status:** **HELD — NOT EXECUTED PENDING EXPLICIT OWNER APPROVAL (`APR-02`)**

---

## 1. Pre-Merge Verification Record

- **Working Tree Cleanliness:** Clean prior to Phase 24 documentation additions; zero untracked secrets or ephemeral test files.
- **Branch Integrity:**
  - `release/v1.0.0-prep` remains untouched at `a6c68ef` (`Phase 21: production deployment plan, Trivy container hardening, metrics telemetry, and docker-compose.production.yml`).
  - `master` remains untouched at `cf5974e` (`v1.0.0-rc1`).
  - `git merge-base release/v1.0.0-prep security/v1.0.0-remediation` resolves cleanly to `a6c68ef04ed31b9a98b909f9d242d3f88a740dd5`.
  - `git merge-tree --write-tree release/v1.0.0-prep security/v1.0.0-remediation` confirms a conflict-free fast-forward relationship (`0` conflicts).
- **Exact Scope of Reviewed Changes Since `release/v1.0.0-prep` (`a6c68ef`):**
  - **Backend Auth & JWT (`PyJWT 2.15.1`):** Replaced `python-jose` (`pyproject.toml`, `security.py`, `deps.py`, `ws_endpoint.py`); locked HTTP & WS decode paths to `algorithms=[settings.ALGORITHM]` (`HS256`) and `options={"require": ["exp", "sub"]}`; added 4 JWT security regression tests (`test_security.py`).
  - **Dockerfiles & Nginx:** `apps/web/Dockerfile` upgraded to `nginxinc/nginx-unprivileged:alpine3.23` + `apk upgrade --no-cache` + `USER 101` (`0` Trivy findings; `nginx.conf` & ports unchanged); `apps/api/Dockerfile` & `docker-compose.production.yml` (`--workers 1`) preserved intact.
  - **PostgreSQL & Alembic:** Zero unintended schema or migration drift (`apps/api/alembic/` untouched; `112/112` PostgreSQL `16.16` tests + `alembic check` + `pg_restore` verified).
  - **CI Workflow (`.github/workflows/ci.yml`):** Added `pip-audit --desc --skip-editable`, Trivy `CRITICAL` fail gates (`api`, `web`), repo secret pattern scan, PostgreSQL+SQLite `pytest`, and Phase 24 Playwright `e2e` job (`needs: [docker]`).
  - **Governance Documentation:** Added Phase 22, Phase 23, and Phase 24 audit/release/handoff reports while preserving all Phase 20–23 history.

---

## 2. Prepared Fast-Forward Merge Commands (Do Not Run Until `APR-02` Approved)

```bash
# 1. Switch to release preparation branch and confirm clean baseline
git checkout release/v1.0.0-prep
git status
git rev-parse HEAD   # Expect a6c68ef...

# 2. Perform strict fast-forward merge from security branch (never rewrite history)
git merge --ff-only security/v1.0.0-remediation

# 3. Verify integrated commit graph, preserved baseline tag, and clean tree
git status
git log -6 --oneline
git tag -l
git rev-parse "v1.0.0-rc1^{commit}"   # Must remain cf5974e62f2c93852d5c94033d0e27df42d724d4
```

> **Master Branch Protection Rule:** Do **not** merge `release/v1.0.0-prep` into `master`/`main` until remote GitHub Actions CI passes on the pushed release branch and explicit owner release authorization (`APR-11`, `APR-12`) is recorded.
