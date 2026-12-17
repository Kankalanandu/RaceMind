# RaceMind — Phase 27 Complete Zero-Cost Infrastructure & Dependency Audit

**Audit Date:** 2026-12-17  
**Repository State Audited:** `release/v1.0.0-prep` @ `dcb0df1aa4457238ebb2ca98bc611cd8a35761dc`  
**Mandatory Policy:** `₹0` (Zero Indian Rupees) total spend; no credit cards unless no free alternative exists (and any such service is excluded from mandatory paths).

---

## 1. Cost Classification Legend

| Classification | Meaning |
|---|---|
| `FREE` | Open-source software or genuinely free tier with no mandatory payment |
| `FREE WITH LIMITS` | Zero-cost usage bounded by compute, memory, storage, bandwidth, or sleep quotas |
| `CONDITIONAL` | Free only under explicit rules (e.g., public repo, non-commercial use, or local hardware) |
| `PAID` | Requires recurring payment or paid subscription |
| `UNKNOWN` | Pricing or current terms not verified |

---

## 2. Full Stack Dependency & Infrastructure Audit

| Component | Current Implementation in Repo | Provider / Software | Classification | Free-Tier Restrictions / Limits | Retention / Sleep / Card | Billing Risk & Recommendation | Migration Complexity |
|---|---|---|---|---|---|---|---|
| **Frontend Framework & UI** | `react` `^19.2.8`, `vite` `^8.3.0`, `tailwindcss` `^4.3.3`, `axios`, `lucide-react` ([`package.json`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/package.json)) | Open Source (MIT) | **`FREE`** | None | N/A | Zero billing risk; retain as-is. | None |
| **Backend API & Auth** | `fastapi`, `uvicorn[standard]` (`--workers 1`), `PyJWT`, `passlib[bcrypt]`, `sqlalchemy`, `alembic`, `httpx` ([`pyproject.toml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/pyproject.toml)) | Open Source (MIT/BSD) | **`FREE`** | None | N/A | Zero licensing cost; keep PyJWT/open-source stack. | None |
| **ML & Simulation Engine** | `numpy`, `scikit-learn` (`ml/models.py`, `ml/service.py`, `simulation/`) | Open Source (BSD) | **`FREE`** | Bounded only by host CPU/RAM | N/A | Heavy fits/Monte Carlo exceed `512 MB`/`10 ms` serverless free caps -> **run locally** for ₹0 reliability. | None |
| **Analytics / Dataframes / PyTorch / XGBoost** | Referenced in platform vision; **not installed** in `pyproject.toml` (`numpy` + `scikit-learn` + SQLAlchemy ORM handle current workloads cleanly) | Open Source (optional future additions) | **`FREE`** | Local hardware only | N/A | Do not bloat Docker runtime images unnecessarily. | None |
| **Container Runtime & Proxy** | `docker-compose.yml`, `docker-compose.production.yml`, `nginxinc/nginx-unprivileged:alpine3.23` (`apps/web/nginx.conf`), `python:3.13-slim` | Docker Desktop Personal / Docker Engine + Nginx (BSD/Apache-2.0) | **`CONDITIONAL`** (Desktop) / **`FREE`** (Linux Engine) | Docker Desktop Personal is free for individual/educational/small-business (<250 staff & <`$10M` revenue); Linux Docker CE is unconditionally free | Local host uptime; No card | No billing if adhering to Personal terms or native Linux Docker Engine. | None |
| **Primary Relational DB** | `postgres:16-alpine` (`postgresql+psycopg2://`, 28 Alembic tables), SQLite for `ENVIRONMENT=test` | Local PostgreSQL 16 / Docker container | **`FREE`** | Local disk & host RAM only | Local persistence on `postgres_data`; No card | **Zero billing risk**; primary authoritative ₹0 database. | None |
| **Managed Cloud DB (Evaluated for Hybrid)** | Not yet provisioned (`settings.py` currently builds `POSTGRES_*` string without `DATABASE_URL` / `sslmode` parameter) | **Neon Free** / Supabase Free / *Render Free PG* | **`FREE WITH LIMITS`** (Neon/Supabase) / **`PAID` after 30d** (Render PG) | Neon: `1 GB` storage, `100 CU-hr/mo`, `5 GB` egress. Supabase: `500 MB`, `5 GB` egress. Render PG expires in `30` days. | Neon suspends at `5 min` (`6h` restore history); Supabase pauses at `7d` (no auto backups). No card for Neon/Supabase free tiers. | **Reject Render Free PG** (30-day deletion cliff!). Use Local PG 16 primary, or **Neon Free** optionally once `settings.py` supports `DATABASE_URL` + `sslmode=require`. | Low (`settings.py` tweak) |
| **Static Frontend Public Host** | Currently served by container Nginx (`apps/web/Dockerfile`) | **Cloudflare Pages** or **GitHub Pages** | **`FREE WITH LIMITS`** (Pages) / **`CONDITIONAL`** (GH Pages) | CF Pages: unlimited bandwidth, `500` builds/mo, `25 MiB`/file. GH Pages: `100 GB/mo`, public repo only, requires `404.html` SPA copy. | Permanent (no inactivity sleep); No card | Zero spending risk; ideal for static frontend if paired with compatible CORS/API host (requires `lib/api.ts` `VITE_API_URL` fix). | Low |
| **Cloud Backend Host (Evaluated for Hybrid)** | FastAPI + WebSocket (`--workers 1`) + scikit-learn (`apps/api/Dockerfile` `761 MB`) | **Render Free Web Service** / CF Workers / Koyeb | **`FREE WITH LIMITS`** | Render: `512 MB` RAM, `0.1 vCPU`, `750 hrs/mo` workspace, `5 GB` Workspace egress (`~15 min` sleep, `30–60s` cold start). CF Workers: `10 ms` CPU cap breaks `scikit-learn`. Koyeb: requires CC (`$29` auth hold). | Ephemeral disk; drops WS when sleeping. Render requires no CC; Koyeb **requires CC**. | Reject Koyeb (CC) & CF Workers Free (`10 ms` CPU). Keep **Full Local Docker** primary; **Render Free** viable only for lightweight HTTP demos with documented cold-start/RAM caps. | Low–Medium |
| **Cloud Storage & Backups** | Local filesystem / PostgreSQL volume (`postgres_data`) | Local SSD + `pg_dump -Fc` (vs Cloudflare R2) | **`FREE`** (Local) | Local hardware disk; **Cloudflare R2 (`10 GB` free) requires Credit Card/PayPal** -> excluded. | User-managed rotation | Store encrypted `pg_dump -Fc` locally + secondary offline/USB/personal drive copy. | None |
| **External Data: OpenF1 API** | `https://api.openf1.org/v1` ([`openf1.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/ingestion/providers/openf1.py)) + `DemoAdapter` + stub `F2`/`WEC` adapters | OpenF1 Community API | **`FREE`** (Historical `2023+`) / **`PAID`** (Live Timing) | Free historical: **`3 req/s`, `30 req/min`**, no auth, `2023+`. Live active-session streaming requires Sponsor tier (**`€9.90/mo`** + OAuth token). | Historical forever free; No card | Under ₹0 policy: use **OpenF1 free historical (`2023+`) + DemoAdapter** only; never fabricate missing live telemetry. | None |
| **Domain, DNS & TLS Certificates** | `localhost` / `127.0.0.1:8080` locally; free hosting subdomains (`*.pages.dev`, `*.onrender.com`) publicly | Localhost HTTP / Provider-managed HTTPS subdomains | **`FREE`** | No custom apex domain required | Provider subdomains auto-issue TLS; No card | Zero domain purchase cost (`₹0`). | None |
| **CI/CD & Container Scanning** | [`.github/workflows/ci.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.github/workflows/ci.yml) + Trivy (`aquasecurity/trivy-action`) + `pip-audit` + `npm audit` + Playwright | GitHub Actions (`Kankalanandu/RaceMind` public repo) | **`CONDITIONAL`** (`FREE` on public repo; `FREE WITH LIMITS` on private) | **Public repo:** standard runners & storage free/unlimited. **Private repo:** `2,000` Linux mins/mo + `500 MB` storage, `$0` default spend limit. | Artifacts up to `90d` max | Keep repo public (zero spend limit) or monitor minutes if ever made private (`$0` cap blocks accidental billing). | None |
| **Monitoring, Logging & Alerts** | `/api/v1/ready`, `/api/v1/health`, `/api/v1/metrics`, `/api/v1/live/ws-metrics`, Docker `json-file` logs | Open Source built-in | **`FREE`** | Local log rotation (`10m` x `5` files); optional external uptime ping (e.g., UptimeRobot free) | Self-managed | Keep local monitoring + never expose `/api/v1/metrics` unauthenticated publicly. | None |
| **Email / Payment / Paid AI** | Not used (`0` SMTP, Stripe, Razorpay, OpenAI, or paid ML API integrations exist in repo) | None | **`FREE`** (Absent) | N/A | N/A | Verified clean via repository `git grep` audit (`0` billing/paid SaaS SDKs). | None |

---

## 3. Summary Audit Verdict on Current Repository

1. **Zero Paid SDKs or Mandatory Paid APIs Exist in Code:** Application logic, `pyproject.toml`, `package.json`, and Dockerfiles use **100% open-source software**.
2. **Primary Cost Trap Eliminated:** Earlier Phase 26 estimates (`~$39/mo` DigitalOcean or `~$51–$85+/mo` AWS) and OpenF1 live sponsorship (`€9.90/mo`) are unnecessary for a **₹0 local-first or zero-cost hybrid deployment**.
3. **Critical Portability Gaps Identified (Code Currently Unmodified Pending Approval):**
   - [`packages/config/racemind_config/settings.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/packages/config/racemind_config/settings.py) builds `postgresql+psycopg2://...` without `DATABASE_URL` / `sslmode=require` support (needed only if connecting to Neon/Supabase free cloud PostgreSQL).
   - [`apps/web/src/lib/api.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/lib/api.ts) hardcodes `baseURL: '/api/v1'` and [`apps/web/src/hooks/useLiveRaceStream.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/hooks/useLiveRaceStream.ts) hardcodes `window.location.host` for `/ws/live` (both work locally behind Nginx Compose proxy, but must honor `VITE_API_URL` / `VITE_WS_URL` if deploying frontend statically on Cloudflare Pages against a separate backend host).
