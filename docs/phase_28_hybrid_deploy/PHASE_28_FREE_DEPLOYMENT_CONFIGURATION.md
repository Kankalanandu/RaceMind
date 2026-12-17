# RaceMind — Phase 28 Free Deployment Configuration Reference

**Purpose:** Define exact environment variables, build commands, and manifest settings for **Cloudflare Pages Free + Render Free + Neon Free PostgreSQL** (`₹0`).  
**Verified Current State:** All templates contain **placeholders only** (`0` secrets or live cloud URLs committed).

---

## 1. Backend Manifest ([`render.yaml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/render.yaml))

- `type: web`, `runtime: python`, `plan: free`, `autoDeploy: false`, `healthCheckPath: /api/v1/ready`
- `buildCommand`: `pip install --upgrade pip && pip install -e ./packages/config && pip install -e ./packages/schemas && pip install -e ./apps/api`
- `startCommand`: `cd apps/api && exec uvicorn src.main:app --host 0.0.0.0 --port $PORT --workers 1`
- Explicit absence of paid database (`Render Postgres` omitted because free tier deletes in `30` days).

## 2. Backend Required Environment Variables (Render Dashboard — Never Commit Values)

| Variable | Example Placeholder / Value | Purpose |
|---|---|---|
| `ENVIRONMENT` | `production` | Disables `/docs`, enforces secret & SSL validators |
| `DEBUG` | `false` | Suppresses interactive Swagger/trace leakage |
| `DATABASE_URL` | `postgresql://<USER>:<PASS>@<HOST>-pooler.<REGION>.aws.neon.tech/<DB>?sslmode=require` | Neon pooled runtime connection (`sync: false`) |
| `SECRET_KEY` | `<RANDOM_64_HEX_CHARS>` (`python -c "import secrets; print(secrets.token_hex(32))"`) | HS256 JWT signing key (`>= 32` bytes) |
| `CORS_ORIGINS` | `["https://<your-site>.pages.dev"]` | Exact Cloudflare Pages origin (`Trusted` CORS only; no wildcard) |
| `TRUSTED_HOSTS` | `["<your-service>.onrender.com","localhost","127.0.0.1"]` | Exact Render host header allowlist |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` / `DB_POOL_RECYCLE` | `5` / `5` / `300` | Conservative pool bounded for Neon free connections & `5m` suspend |

*(For migrations run manually from local workstation: pass `DIRECT_DATABASE_URL="postgresql://<USER>:<PASS>@<HOST>.<REGION>.aws.neon.tech/<DB>?sslmode=require"` without `-pooler` when running `alembic upgrade head`.)*

## 3. Frontend Build & Environment Variables (Cloudflare Pages)

- **Framework preset:** Vite (`apps/web`)
- **Root directory:** `apps/web`
- **Build command:** `npm ci && npm run build` (`tsc -b && vite build`)
- **Build output directory:** `dist`
- **SPA Routing:** Works natively on Cloudflare Pages because `apps/web/public/` omits `404.html` and omits `/* /index.html 200` `_redirects`.
- **Pages Environment Variables (Non-Secret Public URLs Only):**
  - `VITE_API_URL=https://<your-render-service>.onrender.com/api/v1`
  - `VITE_WS_URL=wss://<your-render-service>.onrender.com/ws/live`
  - `VITE_REQUIRE_EXPLICIT_API=true`

## 4. Test Evidence, Limitations & Rollback
- **Evidence:** Local `docker-compose.production.yml` + `apps/web` (`npm run build` + `env.test.ts` + Playwright SPA reload test) verified all config keys cleanly (`render.yaml` verified statically against Render schema; cloud deploy not run).
- **Security & Rollback:** Never put `SECRET_KEY` or `DATABASE_URL` in `VITE_*` variables; revert config files locally if needed.
