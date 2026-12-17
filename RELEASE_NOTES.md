# RaceMind `v1.0.0` Release Notes (Candidate Preparation)

**Release Candidate Baseline:** `v1.0.0-rc1` (`cf5974e`)  
**Release Preparation Branch:** `release/v1.0.0-prep`  
**Target Stack:** FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL 16 + React 19 + TypeScript + Vite 8 + Nginx

---

## Highlights (Phase 19 Staging Hardening + Phase 20 Stabilization)

### Infrastructure & Container Security
- Consolidated containerized stack (`db` PostgreSQL `16-alpine`, `api` `python:3.13-slim`, `web` `nginxinc/nginx-unprivileged:1.27-alpine`) via [`infrastructure/docker/docker-compose.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/infrastructure/docker/docker-compose.yml).
- Removed unused `redis` service, eliminated hardcoded Compose fallback secrets (`${POSTGRES_PASSWORD:?}` and `${SECRET_KEY:?}` required), and removed host `5432` port exposure for PostgreSQL.
- Configured non-root runtime execution (`uid=999` `racemind` for API; `uid=101` `nginx` on port `8080` for Web) and readiness-gated startup (`/api/v1/ready`).
- Configured Nginx reverse proxy for `/api/` and `/ws/` with `proxy_connect_timeout 5s;` to fail fast (`504`/`502`) during backend outages while keeping SPA routing responsive.

### Database & PostgreSQL `16.16` Readiness
- Standardized SQLAlchemy dialect (`postgresql+psycopg2://`) with connection pooling (`pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_recycle=1800`).
- Resolved Alembic migration downgrade cleanup for PostgreSQL ENUM types (`dataqualitystatus`, `ingestionstatus`).
- Added PostgreSQL foreign-key pre-validation in Monte Carlo scenario creation (returning HTTP `404` instead of `500 IntegrityError`).

### Backend, Data Provenance & Provider Reliability
- Enforced fail-fast staging/production secret validation (`>=32`-byte non-default `SECRET_KEY` and non-default `POSTGRES_PASSWORD`) and disabled `/docs`/`/redoc`/`/openapi.json` when `DEBUG=false`.
- Unified JWT decoding on `python-jose` (`HS256` with explicit algorithm enforcement) across HTTP and WebSocket endpoints.
- Hardened [`OpenF1Adapter`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/ingestion/providers/openf1.py) with bounded retry/backoff (`max_retries=3`), HTTP `429` `Retry-After` handling (capped at `30.0s`), `503`/timeout exponential backoff + jitter, split connect/read timeouts, strict `list` response validation, and zero retries on permanent `4xx` responses.
- Updated `pyasn1` (`0.6.5`), `dnspython` (`2.9.2`), `certifi` (`2026.11.20`), and removed unused `PyJWT` from the Python development venv; `npm audit` reports `0` vulnerabilities.

### Frontend & Verification
- Defaulted frontend API calls to relative `/api/v1` for single-origin Nginx proxy operation and resolved React Compiler `immutability` and hook dependency warnings (`oxlint` `0` errors).
- Verified **108/108** backend tests on PostgreSQL `16.16` and SQLite, **0** Ruff errors, and **3/3** Playwright headless Chromium E2E tests against the containerized staging stack.

---

## Known Limitations
Review [`KNOWN_LIMITATIONS.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/KNOWN_LIMITATIONS.md) before authorizing final `v1.0.0` tagging (notably single-worker WebSocket mode `--workers 1`, `OpenF1` + `DemoAdapter`-only ingestion, and unexecuted remote GitHub Actions CI).
