# RaceMind — Phase 27 Beginner-Friendly Zero-Cost Deployment Runbook

**Architecture Covered:** **Architecture A — Full Local Zero-Cost Deployment** (`₹0` spend, full feature parity)  
**Target Stack:** Docker Compose (`postgres:16-alpine`, `racemind-api`, `racemind-web`) + optional direct local Python/Vite dev mode

---

## 1. Prerequisites (Free & Open Source)

1. **Git:** Git CLI installed.
2. **Docker Desktop (Windows/macOS) or Docker Engine + Compose plugin (Linux).**
3. *For direct non-Docker local mode / backup tooling only:* Python `3.13+` (`python -m venv`), Node.js `24+`, PostgreSQL client/server `16` (optional if running `db` in Docker).

---

## 2. Step-by-Step Local Zero-Cost Compose Deployment (Production-Like Stack)

### Step 1: Verify Repository Branch
```bash
git status
git branch --show-current   # Expect release/v1.0.0-prep
```

### Step 2: Generate Out-of-Tree Environment File (Never Commit Secrets)
Copy `.env.example` to a safe local file outside the repo (or `infrastructure/docker/.env`, which is `.gitignore`d):
```powershell
python -c "import secrets; print('POSTGRES_PASSWORD=' + secrets.token_urlsafe(24)); print('SECRET_KEY=' + secrets.token_hex(32))"
```
Create an env file (example `C:\racemind\local_prod.env`) setting:
```dotenv
ENVIRONMENT=production
DEBUG=false
RACEMIND_REGISTRY=racemind
RACEMIND_VERSION=v1.0.0-rc1
POSTGRES_USER=racemind
POSTGRES_PASSWORD=<GENERATED_DB_PASSWORD>
POSTGRES_DB=racemind_prod
SECRET_KEY=<GENERATED_64_HEX_SECRET>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
CORS_ORIGINS=["http://localhost:8080","http://127.0.0.1:8080"]
TRUSTED_HOSTS=["localhost","127.0.0.1","api","web"]
WEB_BIND_IP=127.0.0.1
WEB_PORT=8080
```

### Step 3: Validate Compose Configuration
```bash
cd infrastructure/docker
docker compose -f docker-compose.production.yml --env-file C:\racemind\local_prod.env config --quiet
```

### Step 4: Build & Start Stack (Runs Alembic Migrations Automatically)
`api` runs `alembic upgrade head && exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 1`:
```bash
docker compose -f docker-compose.production.yml --env-file C:\racemind\local_prod.env up -d --build --wait
```

### Step 5: Verify Health, Readiness & Database Migrations
```bash
docker compose -f docker-compose.production.yml --env-file C:\racemind\local_prod.env ps
docker compose -f docker-compose.production.yml --env-file C:\racemind\local_prod.env exec -T api alembic check
```
Verify endpoints in browser or `curl`:
- UI: `http://127.0.0.1:8080/`
- Readiness: `http://127.0.0.1:8080/api/v1/ready` -> `200 {"status":"ready",...}`
- Deep Health: `http://127.0.0.1:8080/api/v1/health` -> `200 {"status":"ok","components":{"api":"healthy","database":"healthy"},...}`

### Step 6: Optional Direct Development Startup (Without Docker Build)
```bash
# Terminal 1: Start only PostgreSQL 16 via Docker (or local PostgreSQL 16)
docker compose -f infrastructure/docker/docker-compose.yml --env-file C:\racemind\local_prod.env up -d db

# Terminal 2: Backend API (--workers 1)
cd apps/api
.\venv\Scripts\activate
alembic upgrade head
uvicorn src.main:app --host 127.0.0.1 --port 8000 --workers 1

# Terminal 3: Frontend Vite Dev Server
cd apps/web
npm run dev   # http://localhost:5173 (proxies /api -> 127.0.0.1:8000)
```

---

## 3. Troubleshooting & Safe Rollback

- **API exits immediately on startup:** Check logs (`docker compose logs api`). Most common causes: `SECRET_KEY` < `32` bytes or equal to dev default, or `POSTGRES_PASSWORD` still placeholder when `ENVIRONMENT=staging|production`.
- **Browser blocked by CORS / Host header:** Ensure `CORS_ORIGINS` and `TRUSTED_HOSTS` are valid JSON arrays matching your exact browser URL (`http://localhost:8080` vs `http://127.0.0.1:8080`).
- **PostgreSQL readiness fails (`503` on `/api/v1/ready`):** Wait for `db` healthy status (`docker compose ps`) and inspect DB logs (`docker compose logs db`).
- **Clean Rollback (Preserves Database Data Volume):**
  ```bash
  docker compose -f docker-compose.production.yml --env-file C:\racemind\local_prod.env down
  ```
  Revert to previous known image tag in `.env` (`RACEMIND_VERSION=...`) or checkout previous commit/tag (`v1.0.0-rc1`) and restore backup before downgrading schema migrations if needed (never `down -v` in production, as `-v` deletes `postgres_data`!).
