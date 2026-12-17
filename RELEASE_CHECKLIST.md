# Release Checklist — RaceMind (`v1.0.0` Release Preparation)

**Baseline Tag Preserved:** `v1.0.0-rc1` (`cf5974e`)  
**Phase:** 20 — Release Governance, CI Verification & Production Release Preparation (`2026-12-17`)

- [x] **VERIFIED — Task A (Changeset Review):** Inspected complete working-tree diff, confirmed zero secrets/ephemeral artifacts tracked; documented in [`RELEASE_CHANGESET_REVIEW.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/RELEASE_CHANGESET_REVIEW.md).
- [x] **VERIFIED — Task B (Dependency Security Audit):** Ran `pip-audit` (remediated `certifi`, `dnspython`, `pyasn1`, `pip`, removed unused `PyJWT`; 3 non-exploitable residual `python-jose`/`ecdsa` advisories accepted) and `npm audit` (`0` vulnerabilities); documented in [`DEPENDENCY_SECURITY_AUDIT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/DEPENDENCY_SECURITY_AUDIT.md). (`trivy`/`docker-scout` image scan: **NOT VERIFIED** locally.)
- [x] **VERIFIED — Task C (OpenF1 Reliability Hardening):** Implemented bounded `429`/`503`/timeout backoff, split connect/read timeouts, strict `list` validation, and zero retries on `400`/`404`; verified with `11/11` tests in `test_openf1_reliability.py` and live probe ([`OPENF1_RELIABILITY_REPORT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/OPENF1_RELIABILITY_REPORT.md)).
- [~] **BLOCKED (Remote) / VERIFIED (Local) — Task D (CI/CD Verification):** Inspected `.github/workflows/ci.yml` and ran all equivalent local checks; remote GitHub Actions execution **BLOCKED — REMOTE CI NOT EXECUTED** (no Git remote; [`CI_VERIFICATION_REPORT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/CI_VERIFICATION_REPORT.md)).
- [x] **VERIFIED — Task E (WebSocket & Scaling Readiness):** Preserved `--workers 1`, verified lifecycle/backpressure/heartbeat/fallback/scoping, documented future Redis architecture ([`WEBSOCKET_PRODUCTION_READINESS.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/WEBSOCKET_PRODUCTION_READINESS.md)).
- [x] **VERIFIED — Task F (Failure & Recovery Completion):** Added Nginx `proxy_connect_timeout 5s;`, executed Web-to-API outage (`200` SPA, `504`/`502` API outage, `200` recovery), DB stop/start/recreation, and PostgreSQL `16.16` `pg_dump`/`pg_restore` ([`FAILURE_RECOVERY_REPORT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/FAILURE_RECOVERY_REPORT.md)).
- [x] **VERIFIED — Task G (Final Regression Suite):**
  - Backend PostgreSQL `16.16`: `108/108` pytest (`18.04s`), Alembic `upgrade/check/downgrade/upgrade/check` (`28` tables, zero drift).
  - Backend SQLite: `108/108` pytest (`13.00s`), Ruff `0` errors.
  - Frontend: `oxlint` `0` errors (`16` warnings), `tsc -b && vite build` (`1.06s`), Playwright E2E `3/3` (`14.8s`) against Docker staging.
  - Infrastructure & Security: `docker compose config --quiet` & `build` & `up -d --wait`, secret scan (`0` leaks), RBAC (`401`/`403`/`200`).
- [x] **VERIFIED — Task H (Release Documentation):** All 12 release/operational documents reviewed, updated, or created with factual classifications.
- [x] **VERIFIED — Task I (Git Release Branch & Commit):** All reviewed Phase 19 & Phase 20 changes staged and committed on `release/v1.0.0-prep` with zero tracked secrets; `v1.0.0-rc1` preserved at `cf5974e`, and `v1.0.0` tagging / remote push held pending explicit authorization.

**Overall Phase 20 Assessment:** **B — RELEASE APPROVAL RECOMMENDED WITH ACCEPTED LIMITATIONS**
