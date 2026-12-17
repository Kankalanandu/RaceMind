# Release Changeset Review — RaceMind Phase 19 -> Phase 20

**Baseline**: `master` @ `cf5974e` (`v1.0.0-rc1`)  
**Review Date**: 2026-12-17  
**Git Remote**: None configured (local repository)

## 1. Hygiene & Secret Safety Check
- `.env` and `apps/api/.env` are excluded by `.gitignore` and `.dockerignore` and are **not tracked**.
- Ephemeral `staging.env` and `apps/api/seed.py` were removed after staging tests.
- No hardcoded secrets or credentials appear in the diff; `docker-compose.yml` enforces `${POSTGRES_PASSWORD:?}` and `${SECRET_KEY:?}` at runtime.

## 2. File-by-File Changeset Review

| File | Category | Why Changed | Necessary | Regression Risk | Test / Verification | Safe for Production |
|---|---|---|---|---|---|---|
| `.dockerignore` | Docker | Exclude `.git`, `.env*`, `venv/`, `node_modules/`, `dist/`, `*.db` from Docker context | Yes | Low (prevents secret/dev DB leakage into image) | Verified during `docker compose build` | Yes |
| `.env.example`, `apps/api/.env.example` | Config | Document staging/prod env separation without dev secrets | Yes | None | Inspected; placeholders only | Yes |
| `.gitignore` | VCS | Ignore Playwright `test-results/` and `playwright-report/` | Yes | None | Verified via `git status` | Yes |
| `.github/workflows/ci.yml` | CI/CD | Add automated CI workflow (Ruff, PostgreSQL Alembic + pytest, Frontend lint/build, Docker builds) | Yes | None (does not publish/deploy) | Validated syntax/commands locally; remote unexecuted | Yes |
| `packages/config/racemind_config/settings.py` | Config / Security | Use `postgresql+psycopg2://` for SQLAlchemy 2.1.x compatibility; add `DEBUG`, `TRUSTED_HOSTS`, and `validate_non_dev_secrets` guard for `staging`/`production` | Yes | Low (dev/test defaults unchanged; staging/prod fails fast on weak/default secrets) | Tested `AppSettings()` rejection in `ENVIRONMENT=staging` + Docker + PostgreSQL pytest | Yes |
| `apps/api/pyproject.toml` | Backend Deps | Upgrade `uvicorn` spec to `uvicorn[standard]>=0.30.0` so `websockets` is installed in clean builds | Yes | Low | Verified `WS /ws/live` `101` inside Docker container | Yes |
| `apps/api/src/database.py` | PostgreSQL | Add `pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_recycle=1800` for PostgreSQL | Yes | Low (SQLite branch unchanged) | Verified 97/97 pytest & DB outage recovery on PostgreSQL 16 | Yes |
| `apps/api/src/main.py` | API / Security | Disable `/docs`/`/redoc`/`/openapi.json` in `staging`/`production` unless `DEBUG`; wire `TrustedHostMiddleware`; add `/api/v1/ready` (`503` on DB outage) | Yes | Low (`/api/v1/health` contract preserved) | Verified `/api/v1/ready` (`200`/`503`), `/api/v1/docs` (`404`), `test_reliability.py` | Yes |
| `apps/api/src/live/ws_endpoint.py` | Security / JWT | Replace leftover `import jwt` (`PyJWT`) with `from jose import JWTError, jwt` | Yes (critical clean-room fix) | Low | Verified container boot & `WS /ws/live` auth in Docker | Yes |
| `apps/api/src/simulation/monte_carlo_service.py`, `apps/api/src/api/v1/endpoints/simulation.py` | PostgreSQL FK Integrity | Validate `Session` existence before insert and return HTTP `404` instead of unhandled PostgreSQL `ForeignKeyViolation` (`500`) | Yes | Low | Verified `404` + valid creation on PostgreSQL 16 in `test_monte_carlo.py` | Yes |
| `apps/api/alembic/versions/47f7a8dca0a9_initial_schema.py`, `36c397cdc2b5_add_ingestionjob_table.py` | Migrations | Drop `dataqualitystatus` and `ingestionstatus` PostgreSQL ENUM types in `downgrade()` | Yes | Low (`checkfirst=True`, SQLite safe) | Verified full `upgrade head -> downgrade base -> upgrade head -> check` on PostgreSQL 16 | Yes |
| `apps/api/tests/conftest.py`, `test_monte_carlo.py`, `test_f002_f003.py`, `test_features.py` | Tests | Support `TEST_DATABASE_URL` for PostgreSQL test execution; align fixtures with PostgreSQL FK enforcement | Yes | None (default SQLite behavior preserved) | 108/108 passed on both SQLite and PostgreSQL 16 (including Phase 20 OpenF1 reliability tests) | Yes |
| `apps/api/src/ingestion/providers/openf1.py`, `apps/api/tests/ingestion/test_openf1_reliability.py` | Ingestion Reliability (Phase 20) | Centralize OpenF1 HTTP calls with `429` `Retry-After` & `503`/timeout exponential backoff + jitter (`max_retries=3`), split connect/read timeouts, strict `list` JSON validation, and zero retries on permanent `4xx` | Yes | Low (preserves `self.timeout` compatibility and existing `normalize_*` methods) | 11/11 unit tests (`test_openf1_reliability.py`), Ruff 0 errors, live OpenF1 probe | Yes |
| `apps/api/Dockerfile`, `infrastructure/docker/docker-compose.yml` | Docker | Remove unused `redis`, remove hardcoded secrets and host `5432` port exposure, run `alembic upgrade head` then `--workers 1` as non-root `racemind`, gate `web` on `api` `service_healthy` | Yes | Low (single-worker documented for in-memory WS) | Verified `docker compose build`, `up -d --wait`, persistence, recovery | Yes |
| `apps/web/Dockerfile`, `apps/web/nginx.conf` | Docker / Nginx | Switch to `nginxinc/nginx-unprivileged:1.27-alpine` (`uid=101`, `:8080`), reverse-proxy `/api/` and `/ws/` to `api:8000` with `proxy_connect_timeout 5s;`, add security headers & healthcheck | Yes | Low | Verified SPA `200`, REST, WebSocket `101`, and fast `504`/`502` failure during API outage | Yes |
| `apps/web/src/contexts/ChampionshipContext.tsx`, `AIInsights.tsx`, `Predictions.tsx`, `Simulation.tsx`, `Strategy.tsx`, `Telemetry.tsx`, `Research.tsx`, `useLiveRaceStream.ts` | Frontend | Default API base to `/api/v1` (instead of `localhost:8000`) for Nginx proxy compatibility; fix `useLiveRaceStream` `immutability` and all `exhaustive-deps` hook warnings | Yes | Low | Verified `oxlint` (`0` errors), `tsc -b`, `vite build`, Playwright `3/3` | Yes |
| `apps/web/package.json`, `package-lock.json`, `playwright.config.ts`, `e2e/staging.spec.ts` | Frontend Security & E2E | Patched 3 high npm advisories via `npm audit fix`; added `@playwright/test` and E2E staging suite | Yes | Low | `npm audit` `0` vulns; Playwright `3/3` passed against Docker staging | Yes |
| Root `*.md` reports | Documentation | Phase 19 & Phase 20 audit, security, reliability, CI, WebSocket, failure recovery, readiness, rollback, and deployment runbook docs | Yes | None | Cross-checked against actual command outputs | Yes |

## 3. Conclusion
All Phase 19 and Phase 20 changes in the working tree are verified, minimal, covered by automated tests or live staging probes, free of tracked secrets, and safe to commit to the `release/v1.0.0-prep` branch.
