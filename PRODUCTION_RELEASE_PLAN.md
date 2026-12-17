# RaceMind — Controlled Production Release Plan (`v1.0.0`)

**Date:** 2026-12-17  
**Target Branch:** `release/v1.0.0-prep` -> PR merge to `master`  
**Preserved Candidate Tag:** `v1.0.0-rc1` (`cf5974e`)

---

## 14-Step Controlled Release Lifecycle

1. **Final Release Approval:** Operator reviews [`PRODUCTION_LAUNCH_CHECKLIST.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/PRODUCTION_LAUNCH_CHECKLIST.md), accepts [`KNOWN_LIMITATIONS.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/KNOWN_LIMITATIONS.md), selects hosting provider/region/domain, and grants explicit written authorization to tag and deploy `v1.0.0`.
2. **Final Regression Validation:** Run `ruff check src tests`, SQLite & PostgreSQL `16` `pytest tests/`, `alembic check`, `npm audit`, `oxlint`, `tsc -b && vite build`, `pip-audit`, Trivy image scan, and Playwright E2E (`3/3`) on the exact release commit (plus verify remote GitHub Actions CI passes once pushed).
3. **Release Commit Verification:** Confirm clean Git working tree (`git status`), verify commit SHA (`git rev-parse HEAD`), verify zero tracked `.env` or secret files.
4. **Release Tag Creation Procedure (Only After Approval):** Preserve `v1.0.0-rc1` intact; create annotated immutable tag `v1.0.0` on the verified `master` merge commit (`git tag -a v1.0.0 -m "RaceMind v1.0.0 production release"`). Never overwrite existing tags.
5. **Docker Image Versioning:** Build and tag exact versioned images matching `RACEMIND_VERSION=v1.0.0` (and SHA tag `git-<shortsha>`): `racemind-api:v1.0.0` and `racemind-web:v1.0.0`. **Never rely on bare `latest` alone in production.**
6. **Pre-Migration Backup & Database Migration Procedure:**
   - Capture pre-upgrade `pg_dump -Fc` snapshot (for upgrades/re-deployments).
   - Run `alembic upgrade head` against target production PostgreSQL `16` database and confirm `alembic check` reports `No new upgrade operations detected.` (Note: `api` image startup runs `alembic upgrade head` idempotently under single-worker rollout).
7. **Deployment Order:**
   1) Provision/verify PostgreSQL `16` (`db` or Managed DB healthy & accessible via private VPC).
   2) Start/deploy `api` (`--workers 1`, `ENVIRONMENT=production`, `DEBUG=false`) and wait for `GET /api/v1/ready` (`200`).
   3) Start/deploy `web` (`127.0.0.1:8080`, `USER 101`) waiting on `api` health check.
   4) Enable/reload TLS-terminating host proxy (`443` -> `127.0.0.1:8080`).
8. **Health Verification:** Confirm `docker compose ... ps` shows all services `(healthy)`, `GET /api/v1/ready` returns `200`, `GET /api/v1/health` returns `"status": "ok"`, `"environment": "production"`, and `GET /api/v1/docs` returns `404`.
9. **Production Smoke Testing:** Verify SPA `GET /` (`200`), admin login + JWT issuance (`200`), RBAC enforcement (`401`/`403`), `/ws/live` WebSocket upgrade (`101` + ping/pong), and read-only championship/event API responses without modifying historical race data or running synthetic test pollution into live tables.
10. **Post-Deployment Monitoring (First 30–60 Minutes):** Watch `docker compose logs -f api web`, `/api/v1/metrics` (`error_count`, `error_rate_pct`, `avg_latency_ms`, `database_pool`, `websocket.dropped_messages`), external uptime probe, and PostgreSQL CPU/connections.
11. **Rollback Triggers:** Immediately initiate [`ROLLBACK_GUIDE.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/ROLLBACK_GUIDE.md) if any of: `/api/v1/ready` fails repeatedly (`>= 2` min), HTTP `5xx` error rate spikes, auth/RBAC breaks, schema corruption/migration error occurs, or SPA fails to render.
12. **Application Rollback:** Stop `api` and `web` (never pass `-v`!), reset `RACEMIND_VERSION` in production `.env` to the prior verified release tag/image (`v1.0.0-rc1` / commit SHA), and bring stack up (`up -d --wait`).
13. **Database Recovery:** If incompatible DDL was applied, stop `api`, snapshot broken state, restore the pre-deployment `pg_dump -Fc` snapshot into a clean DB (preferred for data integrity) or run verified `alembic downgrade <target_rev>` before restarting prior `api` image.
14. **Incident Response:** Preserve logs (`docker compose logs` with `X-Request-ID`), record failing image SHA/version and commit SHA, isolate broken container, verify post-rollback `/api/v1/ready` + smoke suite, and file post-incident root-cause review before re-attempting release.
