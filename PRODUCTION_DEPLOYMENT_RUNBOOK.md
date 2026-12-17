# RaceMind — Production Deployment Runbook (`v1.0.0` Candidate)

**Architecture:** Single-node Docker Compose (`db` PostgreSQL `16-alpine`, `api` FastAPI + Uvicorn `--workers 1`, `web` Nginx Unprivileged `:8080`)  
**Configuration Reference:** [`.env.example`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.env.example) & [`infrastructure/docker/docker-compose.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/infrastructure/docker/docker-compose.yml)

---

## 1. Prerequisites

- Docker Engine + Docker Compose v2/v5 installed on target Linux/Windows host.
- Non-committed environment file `.env` provisioned from `.env.example` with:
  - `ENVIRONMENT=production` (or `staging`)
  - `DEBUG=false`
  - Strong unique `POSTGRES_PASSWORD` (not `racemind_pass`)
  - Cryptographically random `SECRET_KEY` (>= 32 bytes; e.g. `python -c "import secrets; print(secrets.token_hex(32))"`)
  - Restricted `CORS_ORIGINS` and `TRUSTED_HOSTS` matching the public hostname/port
- Terminate TLS at an upstream load balancer or edge reverse proxy forwarding HTTPS traffic to host `${WEB_PORT:-8080}` (and supporting WebSocket `Upgrade` on `/ws/`).

---

## 2. Clean Build & Database Migration Startup

1. **Validate Compose configuration:**
   ```bash
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml config --quiet
   ```
2. **If upgrading an existing deployment, take a pre-upgrade `pg_dump` backup first:**
   ```bash
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml exec -T db \
     pg_dump -U "$POSTGRES_USER" -Fc -d "$POSTGRES_DB" > "pre_deploy_$(date +%Y%m%d_%H%M%S).dump"
   ```
3. **Build and launch containers (auto-executes `alembic upgrade head` in `api` entrypoint with `--workers 1`):**
   ```bash
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml up -d --build --wait
   ```
   Compose enforces startup health dependencies: `db` (`pg_isready`) -> `api` (`GET /api/v1/ready`) -> `web` (`GET /`). Do **NOT** override `--workers 1` in `v1.0.0`.

---

## 3. Post-Deployment Verification Checks

1. **Service health & migration state:**
   ```bash
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml ps
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml exec -T api alembic check
   ```
   Expected `alembic check`: `No new upgrade operations detected.`
2. **HTTP & Security Gate Checks (against host port `${WEB_PORT:-8080}`):**
   - `GET /` returns HTTP `200` (React SPA).
   - `GET /api/v1/ready` returns HTTP `200` with `{"status":"ready","components":{"api":"healthy","database":"healthy"}}`.
   - `GET /api/v1/docs` returns HTTP `404` when `DEBUG=false`.
   - `GET /api/v1/admin/overview` without token returns HTTP `401`; non-superuser token returns HTTP `403`.
   - WebSocket `/ws/live?token=<jwt>` upgrades with HTTP `101`.

---

## 4. Day-2 Operations & Backup Schedule

- **Liveness / Readiness Monitoring:** Poll `/api/v1/ready` (`503` signals PostgreSQL outage) and `/api/v1/health` (`status: "degraded"` when DB is unreachable).
- **Scheduled Backups:** Run regular `pg_dump -Fc` exports off-host and test restoration periodically (`createdb` + `pg_restore`), per [`FAILURE_RECOVERY_REPORT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/FAILURE_RECOVERY_REPORT.md).
- **Safe Teardown:** Use `docker compose --env-file .env -f infrastructure/docker/docker-compose.yml down` to stop containers cleanly **without** `-v` (passing `-v` destroys `postgres_data`).
