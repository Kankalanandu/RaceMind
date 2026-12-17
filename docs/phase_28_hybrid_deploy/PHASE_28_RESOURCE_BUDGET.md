# RaceMind — Phase 28 Performance & Resource Budget

**Purpose:** Establish evidence-based CPU, memory, startup, storage, connection, and bundle budgets comparing real measured local/container footprints against verified free-tier ceilings.  
**Verified Current State:** All runtime measurements below were executed directly in Phase 28 (`2026-12-17`) without fabricated estimates; **actual cloud deployment not performed**.

---

## 1. Measured Resource & Capacity Table

| Resource | Measured Usage (Exact Evidence) | Free-Tier Ceiling | Status / Margin |
|---|---|---|---|
| **API Startup Time** | **`2.93s`** local Python module import (`from src.main import app`); `110.61s` full Compose stack build + PG/API/Web readiness (`--wait`) | `~30–60s` Render cold wake | **PASS** |
| **API Startup & Idle Memory** | **`85.13 MiB`** RSS immediately on local module import; **`89.04 MiB`** (`5.80%` of `1.5 GiB`) idle `docker-api-1` Debian `3.13-slim` (`--workers 1`) | `512 MiB` RAM (Render Free) | **PASS (`17.4%` of limit)** |
| **Normal API Request Memory** | **`88.59 MiB`** RSS after `GET /api/v1/health` (`TestClient` `200`, `0.086s`) | `512 MiB` RAM (Render Free) | **PASS (`17.3%` of limit)** |
| **ML Inference Memory** | **`88.59 MiB`** RSS (`FinishingPositionPredictor` 20 cars); **`168.89 MiB`** RSS after importing `numpy` + `scikit-learn` `Ridge` fit/predict | `512 MiB` RAM / `0.1` vCPU | **PASS for lightweight scoring** (`scikit-learn` batch training should remain local) |
| **Monte Carlo Simulation Memory** | **`168.89 MiB`** peak RSS (`500` grid iterations x `20` cars x `57` laps in **`2.235s`** on local CPU) | `512 MiB` RAM / `0.1` vCPU | **CONDITIONAL** (`~169 MiB` fits RAM at single-request concurrency, but `0.1` vCPU slows CPU-bound sweeps ~10x -> keep large MC sweeps local) |
| **Database Container Idle RAM** | **`64.95 MiB`** (`6.34%` of `1 GiB`, `postgres:16-alpine`) | Neon `100 CU-hr/mo` (scales 0.25–2 CU) | **PASS (scales to 0 after `5m`)** |
| **Database Connection Usage (`--workers 1`)** | Live PostgreSQL `/api/v1/metrics`: **`size=5, checked_out=1, overflow=-4`** (`10` max ceiling via `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=5`) | Neon `0.25 CU`: `112` direct / `10,000` pooled | **PASS (`<9%` of direct cap)** |
| **Frontend Static Bundle (`apps/web/dist`)** | `308.26 kB` (`98.50 kB` gzip) main chunk + `58.63 kB` CSS + lazy chunks (`<1 MB` total, largest file `<310 KB`); container Nginx idle `23.82 MiB` | `25 MiB`/file, `20,000` files, Unlimited BW (CF Pages) | **PASS (`<2%` per-file cap)** |

---

## 2. Commands Executed & Test Evidence
- Container metrics: `docker stats --no-stream --format "STATS {{.Name}} | MEM={{.MemUsage}} ({{.MemPerc}}) | CPU={{.CPUPerc}}"` (`docker-api-1`: `89.04 MiB`, `docker-web-1`: `23.82 MiB`, `docker-db-1`: `64.95 MiB`).
- Python RSS profiler (`GetProcessMemoryInfo` in `apps/api` venv): measured `MEASURE_STARTUP_SEC=2.93`, `IDLE_RSS_MB=85.13`, `AFTER_REQ_RSS_MB=88.59`, `AFTER_PRED_RSS_MB=88.59`, `AFTER_SKLEARN_RSS_MB=168.89`, `AFTER_MC500_RSS_MB=168.89`, `MC500_SEC=2.235`, `PEAK_RSS_MB=168.89`.
- **Render Free Fit Assessment:** Can operate safely for lightweight HTTP/auth/read analytics and calibrated `FinishingPositionPredictor` queries (`85–169 MiB` well below `512 MiB` ceiling) under `--workers 1`, **provided** multi-season `scikit-learn` training, `>=500`-iteration Monte Carlo runs, and bulk OpenF1 ingestion remain on the local workstation.

## 3. Security Implications, Rollback & Remaining Decisions
- Keeping heavy batch endpoints local mitigates OOM restarts and `0.1` vCPU starvation. Adjust `DB_POOL_SIZE`/`DB_MAX_OVERFLOW` cleanly via env vars; revert uncommitted changes via `git checkout -- ...` if needed. Owner approval (`PHASE_28_OWNER_APPROVAL_CHECKLIST.md`) required before commit, push, or manual cloud launch.
