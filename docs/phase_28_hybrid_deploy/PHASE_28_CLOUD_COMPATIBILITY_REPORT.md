# RaceMind — Phase 28 Cloud Provider Compatibility & Trade-Off Report

**Purpose:** Document verified compatibility, free-tier terms, payment rules, and capability restrictions across Cloudflare Pages Free, Render Free, Neon Free PostgreSQL, and OpenF1 Free.  
**Verified Current State:** Terms verified via live documentation lookup in Phases 27–28 (`2026-12-17`); **no accounts created and no cloud deployment executed**.

---

## 1. Official Provider Compatibility Verification

| Provider & Tier | Verified Free Allowances & Limits | Credit Card / Billing Risk | RaceMind Compatibility Assessment |
|---|---|---|---|
| **Cloudflare Pages Free** | **Unlimited static bandwidth**; `500` builds/mo; `20` min build timeout; `25 MiB` max file; `20,000` files; native SPA root `index.html` fallback; auto HTTPS (`*.pages.dev`). | **No credit card required** for Pages Free. *(Note: Cloudflare R2 object storage DOES require CC/PayPal and stays excluded.)* | **Compatible (100% Static UI)** — Build output `<1 MB`, SPA deep links pass refresh without `404.html` hack. |
| **Render Free Web Service** | `512 MB` RAM, `0.1` vCPU, `750` instance hrs/mo per workspace, `5 GB` egress base, spins down after `15` min inactivity (`~30–60s` cold start), ephemeral filesystem, native inbound WebSockets (`active WS keeps awake`). | **No credit card required.** *(Warning: Render Free PostgreSQL expires in `30` days — rejected & excluded from `render.yaml`.)* | **Compatible with Restrictions** — Idle RSS (`85–89 MiB`) fits cleanly; lightweight HTTP/auth/read queries & `FinishingPositionPredictor` fit, while heavy Monte Carlo sweeps (`>500` iter) and bulk ingestion belong local due to `0.1` vCPU / `512 MB` cap & sleep. |
| **Neon Free PostgreSQL 16** | `1 GB` storage/project; `100` CU-hrs/mo; `5 GB` egress; compute suspends after `5` min idle (`~1–2s` wake); `6`-hour restore history window; direct + `-pooler` PgBouncer endpoints; `0.25 CU` supports `112` direct / `10,000` pooled max connections; mandatory SSL. | **No credit card required** on Free plan. | **Compatible with Two Rules** — Must use `-pooler` `DATABASE_URL` (`sslmode=require`) at runtime and non-pooled `DIRECT_DATABASE_URL` for `alembic upgrade head`; external local `pg_dump -Fc` needed for `>6h` backups. |
| **OpenF1 Community API** | Free forever for historical sessions `2023+` (`3 req/s`, `30 req/min`, no auth). Live streaming requires Sponsor tier (`€9.90/mo`). | **No card** (Historical `2023+`). Live tier rejected under `₹0`. | **Compatible (Historical + Demo)** — Live real-time active-session feed returns `UNAVAILABLE` cleanly; never synthesized. |

## 2. Verification Distinction
1. **Locally Verified:** FastAPI + PostgreSQL `16.16` (Alembic, pool `5+5`, SSL URL logic, auth rate limits, RBAC metrics, post-connect WS auth, `pg_dump`/`pg_restore`), Vite build + `env.test.ts` + Playwright SPA reload.
2. **Configuration Verified:** `render.yaml`, `.env.example`, `apps/web/.env.example`, CORS/TrustedHost config.
3. **Official Docs Verified:** Cloudflare Pages, Render Free, Neon Free, OpenF1 (`2026-12-17`).
4. **Cloud Deployment Not Executed:** Owner must execute manual deployment separately after reviewing Phase 28.
