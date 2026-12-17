# RaceMind — Phase 27 Verified Free-Tier Provider Comparison

**Verification Date:** 2026-12-17  
**Verification Basis:** Current official provider documentation and pricing schedules checked via live web search during Phase 27. Unverified terms are flagged; trial-only plans (such as Render 30-day PostgreSQL) are rejected as permanent infrastructure.

---

## 1. Static Frontend Hosting Comparison

| Provider | Free Allowances | Build & Size Limits | SPA Routing Support | HTTPS & Custom Subdomain | Credit Card Required? | Suitability for RaceMind |
|---|---|---|---|---|---|---|
| **Cloudflare Pages** *(Recommended Public Frontend)* | **Unlimited bandwidth**; unlimited requests for static assets; `500` builds/month | `1` concurrent build; `20` min build timeout; `20,000` files / `25 MiB` max per file (`apps/web/dist` is `<1 MB`) | Native root SPA routing cleanly handles unknown routes -> `index.html` cleanly when no conflicting server asset matches | Auto HTTPS on `*.pages.dev` + free custom domain CNAME | **No** | **HIGH** — Ideal `₹0` static host for Vite build (`dist/`). |
| **GitHub Pages** | `100 GB/month` soft bandwidth limit; `10` builds/hour | `1 GB` max published site; **public repository required** on Free plan | Static only: requires duplicating `dist/index.html` -> `dist/404.html` so deep links like `/dashboard` don't `404` | Auto HTTPS on `<user>.github.io/RaceMind` | **No** | **MEDIUM** — Suitable fallback for public repo if SPA `404.html` fallback + Vite `base` path are configured. |

---

## 2. Backend Hosting Comparison (`apps/api`: FastAPI + `uvicorn --workers 1` + `numpy` + `scikit-learn`)

| Provider | Compute & RAM | WebSockets & Background Tasks | Sleep / Cold Start | Storage & Retention | Credit Card Required? | Verdict for RaceMind Backend |
|---|---|---|---|---|---|---|
| **Local Existing Hardware (Docker Compose / Native Python)** *(Primary Backend)* | Full local CPU/RAM (verified `1536 MB` / `1.5` CPU cap in Compose) | Native `--workers 1` WebSockets & long-running Monte Carlo/ML fits | **Zero sleep** when running; full user control | Persistent local SSD (`postgres_data`) | **No** | **BEST (`100%` Feature Parity)** — Runs full ML, simulation, WS, PostgreSQL 16, ingestion reliably for `₹0`. |
| **Render Free Web Service** | `512 MB` RAM, `0.1` vCPU, `750` instance hrs/mo per workspace, `5 GB` Workspace egress base | Native inbound WebSockets supported (`active WS keeps awake`); long ML/Monte Carlo fits risk `512 MB` OOM or slow `0.1` vCPU execution | Sleeps after `15 min` total inactivity (`~30–60s` cold start) | **Ephemeral filesystem** (local files wiped on restart/sleep) | **No** | **LIMITED / SECONDARY** — Viable only for lightweight API demo/read inference; **unsuitable** for heavy Monte Carlo/ML training or always-on WS. |
| **Cloudflare Workers (Python / Free Plan)** | `128 MB` isolate RAM, **`10 ms` CPU time limit/request**, `100k` req/day | WS requires Durable Objects; Pyodide/Wasm wheels cannot reliably run heavy `scikit-learn`/`scipy` within **`10 ms`** CPU | Zero VM sleep (V8 isolate) | Stateless (`64 MiB` max bundle) | **No** (Workers Free) | **UNSUITABLE** — `10 ms` CPU & `128 MB` RAM incompatible with RaceMind's FastAPI + `scikit-learn` + Monte Carlo engine. |
| **Koyeb Free Tier** | `512 MB` RAM, `0.1` vCPU, `2 GB` ephemeral SSD (Frankfurt / Washington D.C.) | Limited by `512 MB` & `0.1` vCPU | Deep sleep after `1h` idle (`1–5s` cold start) | Ephemeral disk | **Yes** (`$29` pre-auth hold) | **REJECTED** — Violates zero-cost credit-card avoidance rule where free/local options exist. |

---

## 3. PostgreSQL 16 Database Hosting Comparison

| Provider | Storage & Compute Quota | Inactivity / Expiration | Backups & PITR | Connections & SSL | Credit Card Required? | Verdict |
|---|---|---|---|---|---|---|
| **Local PostgreSQL 16 / `postgres:16-alpine` Compose** *(Primary DB)* | Host SSD & RAM (`1 GB` limit in prod Compose; `max_connections=100`) | **Never sleeps or expires** | Full `pg_dump -Fc` + verified `pg_restore` + local snapshots | Internal Docker bridge or localhost TCP; unlimited retention | **No** | **BEST** — Zero suspension, zero storage cliff, verified in Phase 24A (`28` tables, `112/112` pytest). |
| **Neon Free PostgreSQL** *(Optional Cloud DB)* | **`1 GB` storage/project**, `100` CU-hours/mo (autoscales up to `2` CU), `5 GB` egress | Compute suspends after **`5 min` idle** (`~1–2s` cold wake); **never expires** | Instant restore history window capped at **`6 hours` (`1 GB` changes max)** on Free tier | Pooler/direct; **SSL (`sslmode=require`) mandatory** | **No** | **BEST FREE CLOUD POSTGRES** — Portable with SQLAlchemy + Alembic once `settings.py` accepts `DATABASE_URL`; must still run local `pg_dump` for `>6h` backups! |
| **Supabase Free PostgreSQL** | **`500 MB` database**, `5 GB` egress/mo, shared CPU/RAM | **Pauses after `7 days` inactivity** (manual unpause via dashboard) | **Zero automated backups / zero PITR** on Free tier | Connection pooler; SSL required | **No** | **SECONDARY** — Smaller `500 MB` cap, 7-day pause, and zero free backups make Neon Free strictly better if cloud DB is used. |
| **Render Free PostgreSQL** | `1 GB` storage, `256 MB` RAM | **Expires permanently after `30 days`** (+ 14d grace deletion) | Upgrade required to survive day 30 | Internal/external TLS | **No** | **REJECTED** — 30-day hard deletion cliff violates zero-cost durability. |

---

## 4. Storage, CI/CD, Monitoring & Data Source Comparison

| Category | Provider / Tool | Verified Free Limits & Terms | Credit Card? | Audit Decision |
|---|---|---|---|---|
| **Object Storage** | Cloudflare R2 (`10 GB` free) vs **Local Filesystem** | Cloudflare R2 offers `10 GB` free + `$0` egress **but requires a Credit Card/PayPal upfront** | **Yes (R2)** / **No (Local)** | **Exclude R2**; use local SSD + DB metadata + encrypted local/secondary copies. |
| **CI/CD** | GitHub Actions (`Kankalanandu/RaceMind`) | **Public repo:** standard Linux runners & cache/artifact storage unlimited/free. **Private repo:** `2,000` mins/mo (`500 MB` storage, `$0` default hard cap). | **No** | **USE** (Verified passing in Run `50033689452`). |
| **Telemetry / Race Data** | **OpenF1 API** + `DemoAdapter` | **OpenF1 Historical (`2023+`):** free forever, no auth, **`3 req/s`, `30 req/min`**. Active **live session streaming requires `€9.90/mo` Sponsor tier**. | **No** (Historical) / **Paid** (Live) | **USE Free Historical + DemoAdapter only**; mark active-session live feed `UNAVAILABLE` unless demo/replay mode is active. |
| **Monitoring & Logs** | Built-in `/api/v1/ready`, `/health`, `/metrics`, Docker `json-file` logs | Completely free locally (`10m` x `5` rotation). Optional free external ping (uptime monitor) on `1` endpoint. | **No** | **USE built-in endpoints locally**; block public `/api/v1/metrics` if exposed externally. |
