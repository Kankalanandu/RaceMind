# Staging Test Report — RaceMind (Phase 19)

**Date**: 2026-12-17  
**Baseline**: `cf5974e` (`v1.0.0-rc1`) + Phase 19 staging/PostgreSQL/security fixes.

## 1. Backend Validation (`apps/api`)
- **SQLite Test Suite (`pytest tests/ --tb=short -q`)**: **VERIFIED** — `97 passed, 0 failed` (`13.37s`, 2 upstream Starlette/FastAPI `TestClient` warnings).
- **PostgreSQL 16.16 Test Suite (`TEST_DATABASE_URL=postgresql+psycopg2://... pytest tests/ --tb=short -q`)**: **VERIFIED** — `97 passed, 0 failed` (`18.08s`, 2 upstream warnings).
- **Backend Linter (`ruff check src tests`)**: **VERIFIED** — `0 errors`.
- **Coverage across domains**: Auth & JWT, RBAC, Championships, Events/Seasons/Races/Circuits, Drivers/Constructors, Telemetry/Weather/Strategy, Analytics, ML Feature Leakage & Predictions, Deterministic Simulation, Monte Carlo Simulation, Admin Ingestion/Audit, Research SQL-injection safety, WebSockets, Health/Readiness/Metrics.

## 2. Data Integrity, Provenance & ML Validation
- **Telemetry Provenance (`tests/test_f002_f003.py`, `tests/live/test_live_race.py`)**: **VERIFIED** — Missing telemetry or circuit length returns `status="UNAVAILABLE"` / `provenance="UNKNOWN"`; removed remaining `t1.speed or 220` fallback; `DEMO` vs `REAL` strictly tagged.
- **Championship-Agnostic Rules (`tests/test_f004_tyre_models.py`, `tests/ml/test_phase8.py`)**: **VERIFIED** — `TyreDegradationEstimator` reads `Championship.configuration` and returns `-1` (`INSUFFICIENT DATA`) when unconfigured.
- **ML Temporal Leakage Guard (`tests/test_features.py`)**: **VERIFIED** — Historical `FeatureExtractor` excludes current and future sessions/rounds.

## 3. OpenF1 External Connectivity (`OpenF1Adapter`)
- **Live External API Calls (`https://api.openf1.org/v1`)**: **VERIFIED**
  - `fetch_meetings()`: `25` meetings returned (`Pre-Season Testing` normalized cleanly).
  - `fetch_drivers()`: `22` drivers returned (`NOR`, `openf1` normalized cleanly).
  - `fetch_sessions()`: `123` sessions returned (`Day 1`, `9462`).
  - `fetch_laps("9462")`: `1236` laps; `fetch_weather("9462")`: `279` observations.
- **Error & Timeout Resilience**: **VERIFIED** — Nonexistent `session_key=999999999` returned HTTP `404` (`HTTPStatusError` raised, no fabricated fallback); `0.0001s` timeout raised `ConnectTimeout`; invalid endpoint raised HTTP `400`.
- **Retry / Rate-Limit Policy**: **NOT IMPLEMENTED** — `OpenF1Adapter` uses single-shot `httpx.AsyncClient.get` + `raise_for_status()` without automatic `429` retry/backoff (documented as a known operational limitation).

## 4. Frontend & Browser E2E Validation (`apps/web`)
- **Frontend Lint (`npm run lint` / `oxlint`)**: **VERIFIED** — `0 errors`, `16 warnings` (reduced from `35` by resolving `useLiveRaceStream.ts` `react(immutability)` and all `react-hooks(exhaustive-deps)` warnings; remaining `16` are `15` harmless `react(set-state-in-effect)` compiler advisories + `1` `react(only-export-components)` Fast Refresh advisory).
- **TypeScript & Vite Build (`npm run build`)**: **VERIFIED** — `tsc -b` `0 errors`; `vite build` `984ms` (largest chunk `306.02 kB`, `97.86 kB` gzip).
- **Playwright Browser E2E (`npx playwright test` via headless Edge against `http://127.0.0.1:8080`)**: **VERIFIED** — `3/3` suites passed (`14.7s`):
  1. Unauthenticated redirect to `/login` + invalid credentials error banner.
  2. Authenticated non-admin user: `ChampionshipSelector` (`Formula 1`), all 12 core routes (`/`, `/live`, `/races`, `/drivers`, `/constructors`, `/circuits`, `/telemetry`, `/strategy`, `/insights`, `/predictions`, `/simulation`, `/research`), provenance labels (`PREDICTION`, `SIMULATION`), Admin RBAC restriction (`Access Restricted` / `HTTP 403 Forbidden`), and mobile (`375x812`) rendering with `0` page errors and `0` 5xx responses.
  3. Admin console access + clicking `Full Sync (All)` to synchronously ingest Demo data into PostgreSQL and verify populated `/drivers`, `/races`, `/circuits`, `/predictions`, `/simulation` pages.

## 5. CI/CD Validation
- Added `.github/workflows/ci.yml` covering Backend (`ruff`, PostgreSQL 16 Alembic `upgrade`/`check`, `pytest`), Frontend (`oxlint`, `tsc -b`, `vite build`), and Docker (`docker compose config --quiet`, `docker build` for `api` and `web` without publishing).
- GitHub Actions cloud execution: **NOT TESTED** (workflow added locally; requires push to GitHub runner to execute in GitHub Actions).
