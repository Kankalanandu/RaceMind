# Docker Validation Report — RaceMind (Phase 19)

**Date**: 2026-12-17  
**Docker Engine**: `29.10.2` (Docker Desktop `4.103.0`, `docker-vmm` backend, `linux/amd64`)  
**Docker Compose**: `v5.8.1`  
**WSL 2**: Not installed on host (`wsl --status`: not installed; Docker Desktop runs via `docker-vmm`).

## 1. Fixes Applied to Container Architecture
1. Added root `.dockerignore` excluding `.git`, `.env*`, `**/venv`, `**/node_modules`, `**/dist`, `**/*.db`, and caches so secrets and dev databases are never copied into build contexts.
2. Hardened `infrastructure/docker/docker-compose.yml`:
   - Removed deprecated `version: '3.8'` key and unused `redis` service (`apps/api` has zero Redis usage).
   - Replaced hardcoded `POSTGRES_PASSWORD` and `SECRET_KEY` with required `${POSTGRES_PASSWORD:?}` / `${SECRET_KEY:?}` variable substitution.
   - Removed public `5432:5432` host port mapping on `db` (internal `racemind_internal` bridge network only).
   - Configured `api` healthcheck on `/api/v1/ready` (`503` if DB down) and `web` `depends_on: api: condition: service_healthy`.
3. Hardened `apps/api/Dockerfile`:
   - Added `uvicorn[standard]` (including `websockets`) in `apps/api/pyproject.toml` and replaced leftover `import jwt` in `apps/api/src/live/ws_endpoint.py` with `python-jose`.
   - Runs as non-root `racemind` (`uid=999`), executes `alembic upgrade head` then `uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 1`.
4. Hardened `apps/web/Dockerfile` & `apps/web/nginx.conf`:
   - Switched to non-root `nginxinc/nginx-unprivileged:1.27-alpine` (`uid=101`, port `8080`), added `/api/` and `/ws/` WebSocket upgrade proxying to `http://api:8000`, added security headers and `HEALTHCHECK`.
   - Updated frontend pages (`ChampionshipContext.tsx`, `AIInsights.tsx`, `Predictions.tsx`, `Simulation.tsx`, `Strategy.tsx`, `Telemetry.tsx`) to default `API_BASE` to `/api/v1`.

## 2. Validation Results

| Check | Status | Observed Evidence |
|---|---|---|
| `docker compose config --quiet` | **VERIFIED** | Exit code `0` with staging env file. |
| `docker compose build` (`api` & `web`) | **VERIFIED** | Both multi-stage images built cleanly (`docker-api`, `docker-web`). |
| `docker compose up -d --wait` | **VERIFIED** | `db`, `api`, and `web` all reached `(healthy)` status. |
| Non-root container privileges (`id`) | **VERIFIED** | `api`: `uid=999(racemind)`; `web`: `uid=101(nginx)`. |
| PostgreSQL network isolation | **VERIFIED** | `db` exposes `5432/tcp` internally only; `web` exposes `0.0.0.0:8080->8080/tcp`. |
| In-container `alembic check` | **VERIFIED** | `No new upgrade operations detected.` |
| Reverse-proxied SPA, REST & WebSocket (`/ws/live`) | **VERIFIED** | `GET /` `200`, `GET /api/v1/ready` `200`, `GET /api/v1/health` `200`, `POST /auth/register` & `/auth/login` `200`, `WS /ws/live` `101` (`connection_status` + `ping`/`pong`). |
| Persistence across `db` container recreation | **VERIFIED** | After `docker compose up -d --force-recreate --wait db` + `restart api`, login with previously registered staging user returned `200`. |
| Outage & recovery (`stop db` -> `start db`) | **VERIFIED** | `/api/v1/ready` returned `503`, `/api/v1/health` returned `200 (degraded)`, and both recovered to `200 (ok/ready)` on restart. |
