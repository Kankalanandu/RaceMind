# RaceMind — Phase 28 Hybrid Cloud Implementation Report

**Purpose:** Record the verified code, configuration, and security changes implementing **Architecture B (Cloudflare Pages Free + Render Free + Neon Free PostgreSQL)** at **`₹0`** while preserving 100% local Docker/PostgreSQL functionality.  
**Verified Current State:** `release/v1.0.0-prep` (`dcb0df1aa4457238ebb2ca98bc611cd8a35761dc` base + uncommitted local Phase 28 changes awaiting owner review; nothing committed, staged, or pushed).

---

## 1. Implementation Architecture

```mermaid
flowchart LR
    Browser["User Browser"] -->|"HTTPS (*.pages.dev)"| CF["Cloudflare Pages Free (Static Vite Build)"]
    CF -->|"HTTPS REST (VITE_API_URL)"| Render["Render Free Web Service (FastAPI --workers 1, $PORT)"]
    CF -->|"WSS + Post-Connect Authenticate (VITE_WS_URL)"| Render
    Render -->|"PostgreSQL sslmode=require (DATABASE_URL, pool 5+5)"| Neon[("Neon Free PostgreSQL 16 (1 GB, Suspend 5m)")]
    Local["Local Hardware (Docker Compose / Dev)"] -->|"Alembic DIRECT_DATABASE_URL / Heavy ML / Monte Carlo / pg_dump"| Neon
```

## 2. Implementation Details & Files Changed

- **Frontend Portability ([`env.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/lib/env.ts), [`api.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/lib/api.ts), [`ChampionshipContext.tsx`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/contexts/ChampionshipContext.tsx), [`useLiveRaceStream.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/hooks/useLiveRaceStream.ts), 5 page modules, [`apps/web/.env.example`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/.env.example)):**
  - Centralized `resolveApiBaseUrl` / `resolveWebSocketUrl` supporting `VITE_API_URL`, independent `VITE_WS_URL`, HTTPS `wss://` safety checks, mixed-content blocking, and `VITE_REQUIRE_EXPLICIT_API=true` missing-URL error enforcement while keeping local `/api/v1` proxy defaults intact.
  - Updated `useLiveRaceStream.ts` to connect cleanly to `/ws/live` without `?token=` in query strings, authenticating via post-connect `{ type: 'authenticate', token }` before sending `subscribe`.
- **Backend DB Portability ([`settings.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/packages/config/racemind_config/settings.py), [`database.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/database.py), [`alembic/env.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/alembic/env.py), [`.env.example`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.env.example)):**
  - Added `DATABASE_URL` & `DIRECT_DATABASE_URL` (for non-pooled Alembic migrations), normalized `postgres://` -> `postgresql+psycopg2://`, enforced `sslmode=require` on all remote DB hosts without logging passwords, and lowered default single-worker pool size to `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=5`, `DB_POOL_RECYCLE=300`.
- **Security Hardening ([`rate_limit.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/core/rate_limit.py), [`auth.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/api/v1/endpoints/auth.py), [`main.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/main.py), [`live.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/api/v1/endpoints/live.py), [`ws_endpoint.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/ws_endpoint.py)):**
  - Added process-local sliding-window rate limits returning HTTP `429` + `Retry-After` on `/api/v1/auth/login` (`10/60s` default) and `/api/v1/auth/register` (`5/60s` default).
  - Restricted `/api/v1/metrics` and `/api/v1/live/ws-metrics` to `get_current_superuser` (`401`/`403`) while preserving public `/api/v1/health` and `/api/v1/ready`.
  - Rejected `?token=` WS query strings (`1008`) and blocked unauthenticated `subscribe`/`request_snapshot` frames.
- **Free Hosting Config ([`render.yaml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/render.yaml), [`apps/api/Dockerfile`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/Dockerfile)):**
  - Configured `plan: free`, `runtime: python`, `--port $PORT --workers 1`, `/api/v1/ready`, zero destructive startup DDL, zero paid DB.

## 3. Commands Executed & Test Evidence
- Backend SQLite `pytest tests/`: `117 passed` (`2 warnings`). PostgreSQL `16.16` `pytest tests/`: `117 passed in 20.92s`. Ruff (`src tests settings.py`): `0` errors. `pip-audit --skip-editable`: `0` CVEs.
- Frontend `node --test tests/env.test.ts`: `4/4 passed`. `oxlint`: `0` errors (`16` warnings). `tsc -b && vite build`: `1.09s`. `npm audit`: `0` CVEs. Playwright staging E2E: `3/3 passed (16.5s)`.

## 4. Limitations, Security, Rollback & Remaining Owner Decisions
- **Limitations:** Render Free sleeps after `15m` (`512 MB`/`0.1 vCPU`, in-memory rate limit resets on restart, WS drops on sleep); Neon Free sleeps after `5m` (`1 GB`, `6h` restore history). Heavy ML training, large Monte Carlo runs, and backups must stay local.
- **Rollback:** All changes remain uncommitted in the local working tree (`git checkout -- ...` restores `dcb0df1` cleanly if undesired).
- **Remaining Owner Decisions:** Approval to commit reviewed changes, push to `origin`, create external free accounts manually, and authorize cutover ([`PHASE_28_OWNER_APPROVAL_CHECKLIST.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/docs/phase_28_hybrid_deploy/PHASE_28_OWNER_APPROVAL_CHECKLIST.md)).
