# Release Checklist — RaceMind (Phase 18)

**Release Candidate**: `v1.0.0-rc1`  
**Verification Date**: 2026-12-17  

## 1. Environment Baseline & Version Control
- [x] Git repository initialized and clean release commit tagged (`v1.0.0-rc1`).
- [x] Backend test suite (`pytest tests/ --tb=short -q`): **PASSED** (`97 passed, 2 upstream Starlette/FastAPI warnings`).
- [x] Backend linter (`ruff check src tests`): **PASSED** (`0 errors`).
- [x] Frontend linter (`npm run lint` / `oxlint`): **PASSED** (`0 errors`, 35 React hook/compiler warnings).
- [x] Frontend TypeScript & Vite production build (`npm run build`): **PASSED** (`tsc -b` 0 errors; `vite build` 907ms; largest chunk `294.82 kB`).

## 2. Environment Reproduction & Dependencies
- [x] Backend virtual environment (`apps/api/venv`) verified; `[tool.pytest.ini_options] pythonpath = ["."]` configured in `apps/api/pyproject.toml` so manual `PYTHONPATH` injection is no longer required.
- [x] Authoritative JWT dependency unified on `python-jose[cryptography]`.
- [x] Frontend dependencies and production bundle verified in `apps/web/dist`.
- [ ] Containerized deployment (`docker compose up`): **NOT VERIFIED LOCALLY** (`docker` CLI not installed in host environment).

## 3. Configuration & Security Release Gate
- [x] Environment templates (`.env.example`, `apps/api/.env.example`) present; `.env` excluded via `.gitignore`.
- [x] Source code secret scan (`apps/api/src`, `apps/web/src`, `packages`): **PASSED** (0 committed secrets/keys).
- [x] Security headers active (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection`, `Referrer-Policy`, `X-Request-ID`).

## 4. Database Release & Migration Verification
- [x] Clean SQLite database Alembic migration chain (`alembic upgrade head` from base through `7afefdf6c436`): **PASSED**.
- [x] Migration rollback & re-upgrade (`alembic downgrade 1c4b1d530316` -> `alembic upgrade head`): **PASSED**.
- [x] Schema parity check (`alembic check` vs SQLAlchemy ORM `Base.metadata`): **PASSED** (`No new upgrade operations detected`).
- [ ] Live PostgreSQL migration/restart test: **NOT VERIFIED LOCALLY** (no PostgreSQL instance running on host; SQLite used via `ENVIRONMENT=test`).

## 5. Backend Startup, Health, Auth & API Smoke Test
- [x] Uvicorn live startup (`uvicorn src.main:app`) & `/api/v1/health`: **PASSED** (`200 OK`, `status: ok`, `database: healthy`).
- [x] `/api/v1/metrics` observability endpoint: **PASSED** (`200 OK`).
- [x] Authentication (`/api/v1/auth/login` JWT issuance) & RBAC (`/api/v1/admin/overview` `401` unauthenticated / `200` superuser): **PASSED**.
- [x] Core API endpoints (`/api/v1/championships`, `/api/v1/drivers/`, `/api/v1/events/seasons`, `/api/v1/models`): **PASSED** (`200 OK`).

## 6. Data Integrity, Championship Context, ML & Simulation Certification
- [x] ML temporal leakage protection (`tests/test_features.py`, `tests/ml/test_phase8.py`): **PASSED**.
- [x] Live telemetry trust & unavailable/demo provenance (`tests/test_f002_f003.py`, `tests/live/test_live_race.py`): **PASSED** (synthetic live fallback eliminated; `UNAVAILABLE` / `DEMO` / `REAL` explicit).
- [x] Championship-agnostic tyre & circuit rules (`tests/test_f004_tyre_models.py`, `src/ml/service.py`): **PASSED**.
- [x] Deterministic & Monte Carlo simulation isolation (`tests/simulation/test_phase9.py`, `tests/simulation/test_monte_carlo.py`, `tests/e2e/test_full_lifecycle.py`): **PASSED**.

**Overall Status**: ⚠️ **RELEASE READY WITH KNOWN LIMITATIONS**
