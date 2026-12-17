# RaceMind — Phase 27 Zero-Cost Deployment Architectures

**Date:** 2026-12-17  
**Total Budget:** `₹0` (Zero Indian Rupees)  
**Preserved Core Invariants:** `OBSERVED FACT != DERIVED METRIC != PREDICTION != SIMULATION`, single-worker FastAPI (`--workers 1`) while WebSocket state is process-local, strict real-vs-demo provenance.

---

## Architecture A — Full Local Zero-Cost Deployment *(Recommended Primary Architecture)*

Uses 100% existing hardware + Docker Compose (`infrastructure/docker/docker-compose.production.yml` or `docker-compose.yml`) or native local processes. **Delivers 100% of RaceMind features at `₹0` with zero sleep/RAM/storage cliffs.**

```mermaid
flowchart TB
    Browser["User Browser (http://localhost:8080 or http://localhost:5173)"]
    Nginx["racemind-web (Nginx Unprivileged Alpine 3.23, Port 8080, Non-Root UID 101)"]
    API["racemind-api (FastAPI + Uvicorn --workers 1, Port 8000, Non-Root UID 999)"]
    DB[("PostgreSQL 16 (postgres:16-alpine, Volume postgres_data, Internal Network)")]
    ML["Local Analytics, scikit-learn ML & Monte Carlo Simulation"]
    Storage[("Local Storage / Backups (pg_dump -Fc .dump archives)")]
    OpenF1["OpenF1 Free Historical API (2023+, <=3 req/s, <=30 req/min)"]
    Demo["Explicit DemoAdapter (Sample JSON Provenance = DEMO)"]

    Browser -->|"HTTP / & /api/* & WS /ws/*"| Nginx
    Nginx -->|"/api/* HTTP/1.1"| API
    Nginx -->|"/ws/* WebSocket Upgrade"| API
    API -->|"SQLAlchemy Pool (30 max, pre_ping)"| DB
    API --> ML
    API -->|"Manual / Scheduled pg_dump & pg_restore"| Storage
    API -->|"HTTPS GET (Bounded Retry 429/503)"| OpenF1
    API -->|"Explicit Demo Mode Only"| Demo
```

### Architecture A Characteristics
- **WebSockets:** Full bidirectional streaming (`--workers 1` preserved cleanly).
- **ML & Monte Carlo:** Unconstrained by `512 MB` or `10 ms` cloud limits.
- **Database:** `postgres:16-alpine` persistent volume `postgres_data` (`28` Alembic tables, zero 30-day expiry or 5-min sleep).
- **Monitoring:** Local `/api/v1/ready`, `/api/v1/health`, `/api/v1/metrics`, Docker `json-file` log rotation (`50 MB` cap per container).
- **Zero-Cost Limitation:** Only real-time telemetry *during active live F1 sessions* is `UNAVAILABLE` without OpenF1's €9.90/mo Sponsor tier; all historical `2023+` sessions, analytics, ML, simulations, and explicit `DEMO` sessions operate fully.

---

## Architecture B — Hybrid Free-Tier Internet Deployment *(Optional Zero-Cost Public Showcase)*

Combines free permanent cloud tiers (zero credit card required) for public browsing while keeping heavy ML, Monte Carlo batch runs, authoritative backups, and full-throughput simulation local.

```mermaid
flowchart LR
    Internet["Public User Browser"]
    CF["Cloudflare Pages (React/Vite Static UI, Free Unlimited Bandwidth, HTTPS)"]
    Render["Render Free Web Service (FastAPI HTTP API, 512MB RAM / 0.1 vCPU, 15m Sleep)"]
    Neon[("Neon Free PostgreSQL 16 (1 GB Storage, 100 CU-hr/mo, 5m Auto-Suspend, SSL Required)")]
    OpenF1["OpenF1 Free Historical API (2023+, 3 req/s)"]
    Local["Local Developer Workstation (Heavy ML Fits, Large Monte Carlo, pg_dump Backups -> Secondary Offline Copy)"]

    Internet -->|"HTTPS (*.pages.dev)"| CF
    CF -->|"HTTPS REST (VITE_API_URL, strict CORS)"| Render
    Render -->|"PostgreSQL + sslmode=require (DATABASE_URL)"| Neon
    Render -->|"Historical Read Ingestion"| OpenF1
    Local -->|"Direct SSL Ingestion / Heavy ML / Backups (pg_dump)"| Neon
```

### Hybrid Boundaries & What Is Intentionally Unavailable Publicly at `₹0`
1. **Sleep & Cold Starts:** Render Free sleeps after `15` min inactivity (`30–60s` wake delay); Neon sleeps after `5` min (`1–2s` wake delay).
2. **Heavy Compute Guard:** Large Monte Carlo scenario sweeps (`>= 1,000` simulations) and full-race multi-driver high-frequency telemetry ingestion risk Render's `512 MB` RAM limit -> **run heavy ingestion & ML training locally against the same DB** (or restrict public simulation iterations cleanly).
3. **WebSocket Degraded Mode:** When Render Free sleeps, active WebSockets drop (`connectionStatus = OFFLINE`/`RECONNECTING` -> automatic HTTP polling fallback). If WebSockets are disabled in a pure HTTP edge setup, Live telemetry UI explicitly displays `UNAVAILABLE` without fabricating data.
4. **Metrics Isolation:** Public edge/app configuration must block or require admin auth on `/api/v1/metrics` & `/api/v1/live/ws-metrics`.
5. **Pre-requisite Portability Changes *(Held for Owner Approval in `PHASE_27_MIGRATION_PLAN.md`)*:**
   - Support optional `DATABASE_URL` + `POSTGRES_SSLMODE` in `packages/config/racemind_config/settings.py`.
   - Support `VITE_API_URL` in `apps/web/src/lib/api.ts` and `VITE_WS_URL` / derived `VITE_API_URL` host in `apps/web/src/hooks/useLiveRaceStream.ts`.
   - Enforce auth rate-limiting & metrics lockdown before any public exposure.

---

## Network & Security Boundary Rules (Both Architectures)

- PostgreSQL port `5432` is **never** bound publicly (`racemind_internal` bridge in Compose; `sslmode=require` on Neon).
- Credentials live solely in out-of-tree `.env` (`.gitignore`d) or Render/Pages encrypted environment variables.
- Frontend bundle contains zero database passwords, JWT secrets, or private keys.
