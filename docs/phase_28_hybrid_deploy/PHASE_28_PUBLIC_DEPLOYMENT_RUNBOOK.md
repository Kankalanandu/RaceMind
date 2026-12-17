# RaceMind — Phase 28 Manual Public Free-Tier Deployment Runbook (`₹0`)

**Purpose:** Beginner-friendly, step-by-step manual instructions for the owner to deploy RaceMind onto **Neon Free + Render Free + Cloudflare Pages Free** at **`₹0`** *after* approving commit/push (`PHASE_28_OWNER_APPROVAL_CHECKLIST.md`).  
**Safety Warning:** **Zero commands in this runbook have been executed against external cloud providers.** Never enter credit card details or select paid plans.

---

## Step 1 — Owner Prerequisites (No Payment Method Needed)
1. Existing GitHub account & repository `https://github.com/Kankalanandu/RaceMind` (with approved Phase 28 code pushed to `release/v1.0.0-prep`).
2. **Neon Account (Free Plan — No Credit Card):** `1 GB` storage, `100` CU-hrs/mo.
3. **Render Account (Hobby/Free Plan — No Credit Card):** `512 MB` RAM / `0.1` vCPU, `750` free hrs/mo.
4. **Cloudflare Account (Pages Free Plan — No Credit Card):** Unlimited static bandwidth.

---

## Step 2 — Database Preparation (Neon Free PostgreSQL)
1. In Neon Console, create a new project (`PostgreSQL 16`, nearest region e.g. Singapore `aws-ap-southeast-1`, **Free tier**).
2. Record **both** connection strings safely (never commit them):
   - **Pooled URL (`DATABASE_URL`):** hostname contains `-pooler`, e.g. `postgresql://user:pass@ep-xxx-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`
   - **Direct URL (`DIRECT_DATABASE_URL`):** hostname does **not** contain `-pooler`, for Alembic migrations & `pg_dump`.
3. From your local workstation (`apps/api`), run schema migrations safely against the **direct** URL (never use `-pooler` for migrations):
   ```powershell
   cd apps/api
   $env:ENVIRONMENT="production"
   $env:SECRET_KEY="temporary-migration-placeholder-at-least-32-chars"
   $env:DIRECT_DATABASE_URL="postgresql://<USER>:<PASS>@<DIRECT_HOST>/<DB>?sslmode=require"
   .\venv\Scripts\alembic.exe upgrade head
   .\venv\Scripts\alembic.exe check
   ```
   Verify output prints `No new upgrade operations detected.` and remove env vars from shell session (`Remove-Item Env:\DIRECT_DATABASE_URL`).

---

## Step 3 — Backend Preparation (Render Free Web Service)
1. Generate a strong secret locally:
   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
2. In Render Dashboard -> **New +** -> **Web Service** -> connect `Kankalanandu/RaceMind`, branch `release/v1.0.0-prep` (or **New Blueprint** reading [`render.yaml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/render.yaml)):
   - **Instance Type:** **Free** (`$0/month`)
   - **Runtime:** Python 3 (`buildCommand`: `pip install --upgrade pip && pip install -e ./packages/config && pip install -e ./packages/schemas && pip install -e ./apps/api`)
   - **Start Command:** `cd apps/api && exec uvicorn src.main:app --host 0.0.0.0 --port $PORT --workers 1` *(strictly `1` worker)*
   - **Health Check Path:** `/api/v1/ready`
3. Set Render Environment Variables (Dashboard -> Environment):
   - `ENVIRONMENT=production`, `DEBUG=false`, `ALGORITHM=HS256`, `WEB_CONCURRENCY=1`
   - `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=5`, `DB_POOL_RECYCLE=300`
   - `DATABASE_URL=<NEON_POOLED_URL_WITH_SSLMODE_REQUIRE>`
   - `SECRET_KEY=<YOUR_GENERATED_64_HEX_SECRET>`
   - `CORS_ORIGINS=["https://<your-pages-project>.pages.dev"]` *(update right after Step 4)*
   - `TRUSTED_HOSTS=["<your-render-service>.onrender.com","localhost","127.0.0.1"]`
4. Deploy and confirm Render logs show `uvicorn` listening cleanly and `https://<your-render-service>.onrender.com/api/v1/ready` returning HTTP `200` (`status: ready`).

---

## Step 4 — Frontend Preparation (Cloudflare Pages Free)
1. In Cloudflare Dashboard -> **Workers & Pages** -> **Create** -> **Pages** -> Connect Git (`Kankalanandu/RaceMind`, branch `release/v1.0.0-prep`).
2. Configure build settings:
   - **Root directory:** `apps/web`
   - **Build command:** `npm ci && npm run build`
   - **Build output directory:** `dist`
3. Set Production Environment Variables (public URLs only, **zero secrets**):
   - `VITE_API_URL=https://<your-render-service>.onrender.com/api/v1`
   - `VITE_WS_URL=wss://<your-render-service>.onrender.com/ws/live`
   - `VITE_REQUIRE_EXPLICIT_API=true`
4. Deploy and copy your live `https://<your-pages-project>.pages.dev` URL; ensure Render's `CORS_ORIGINS` matches it cleanly (redeploy backend if updated).

---

## Step 5 — Initial Admin User Seeding (From Secure Local Machine -> Neon Direct URL)
Run once locally (or create via `/register` then promote in Neon SQL Editor):
```sql
UPDATE users SET is_superuser = true, is_active = true WHERE email = 'your-admin@example.com';
```

---

## Step 6 — Post-Deployment Verification Checklist
- Open `https://<your-pages-project>.pages.dev/races` cleanly AND refresh browser (`F5`) -> SPA loads cleanly without `404`.
- Confirm HTTPS lock icon & zero browser console mixed-content errors.
- Test invalid login -> error toast; >`10` quick logins -> HTTP `429` rate limit.
- Login as normal user -> `/admin` blocked (`403`), `/api/v1/metrics` & `/api/v1/live/ws-metrics` blocked (`403`; anonymous `401`).
- Login as admin -> `/api/v1/metrics` `200`, seed Demo / historical OpenF1 `2023+` event from local workstation or Admin UI, verify Predictions & Strategy views.
- Confirm Live Race WS authenticates cleanly over `wss://` without `?token=` in URL (and falls back cleanly to HTTP polling if Render sleeps/restarts), while heavy Monte Carlo sweeps (`>500` iterations) run on local Docker Compose (`Architecture A`).

---

## Step 7 — Manual Rollback Summary
See [`PHASE_28_ROLLBACK_AND_RECOVERY.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/docs/phase_28_hybrid_deploy/PHASE_28_ROLLBACK_AND_RECOVERY.md) (Cloudflare Pages 1-click deployment rollback, Render manual redeploy of prior Git commit, Neon `pg_restore` from local `.dump` archive).
