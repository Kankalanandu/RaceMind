# Staging Deployment Guide — RaceMind (`v1.0.0-rc1`)

**Phase**: 19 — Staging Deployment & Production Validation  
**Validation Date**: 2026-12-17  
**Baseline Release Candidate**: `cf5974e` (`v1.0.0-rc1`)

## 1. Deployment Architecture
RaceMind runs as a 3-service Docker Compose stack defined in `infrastructure/docker/docker-compose.yml`:
1. **`db`** (`postgres:16-alpine`): Internal PostgreSQL 16 database on private bridge network `racemind_internal` (`5432/tcp` internal only, persisted on named volume `postgres_data`).
2. **`api`** (`apps/api/Dockerfile`): Non-root (`uid=999(racemind)`) Python 3.13 / FastAPI + Uvicorn (`--workers 1`) container. Runs `alembic upgrade head` before starting HTTP/WebSocket serving on internal port `8000/tcp`.
3. **`web`** (`apps/web/Dockerfile`): Non-root (`uid=101(nginx)`) `nginxinc/nginx-unprivileged:1.27-alpine` container serving the Vite 8 SPA on `8080/tcp` and reverse-proxying `/api/` and `/ws/` to `http://api:8000`.

## 2. Environment Separation
| Environment | Purpose | Database | Docs (`/docs`) | Secret Enforcement |
|---|---|---|---|---|
| `development` | Local coding | PostgreSQL / `.env` | Enabled | Dev defaults allowed |
| `test` | Automated `pytest` | SQLite (`test_racemind.db`) or `TEST_DATABASE_URL` | Enabled | Dev defaults allowed |
| `staging` | Pre-production verification | Containerized PostgreSQL 16 (`db:5432`) | Disabled (`404`) | Strict (`AppSettings` fails fast on default/weak `SECRET_KEY` or `POSTGRES_PASSWORD`) |
| `production` | Live operations | Managed PostgreSQL 16+ | Disabled (`404`) | Strict (`AppSettings` fails fast on default/weak `SECRET_KEY` or `POSTGRES_PASSWORD`) |

## 3. Staging Deployment Steps
1. Generate an untracked staging env file from `.env.example`:
   ```bash
   cp .env.example staging.env
   # Set ENVIRONMENT=staging, DEBUG=false, strong POSTGRES_PASSWORD,
   # and >=32-byte random SECRET_KEY:
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
2. Validate Compose configuration:
   ```bash
   cd infrastructure/docker
   docker compose --env-file ../../staging.env config --quiet
   ```
3. Build and start the stack with health wait:
   ```bash
   docker compose --env-file ../../staging.env up -d --build --wait
   docker compose --env-file ../../staging.env ps
   ```
4. Verify readiness and health:
   ```bash
   curl -f http://127.0.0.1:8080/api/v1/ready
   curl -f http://127.0.0.1:8080/api/v1/health
   ```
5. Verify schema parity on PostgreSQL:
   ```bash
   docker compose --env-file ../../staging.env exec -T api alembic check
   ```

## 4. Native Windows PostgreSQL vs. Docker PostgreSQL
- Native Windows `postgresql-x64-19` (`psql 19.0`) is present and listening on host `127.0.0.1:5432`.
- Staging Compose keeps `db` (`postgres:16-alpine`) **unexposed on the host** (internal `racemind_internal` network only) to avoid host port conflicts on `5432` and prevent public database exposure.
