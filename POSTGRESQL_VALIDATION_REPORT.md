# PostgreSQL Validation Report — RaceMind (Phase 19)

**Date**: 2026-12-17  
**Target Engine Verified**: PostgreSQL `16.16` (`postgres:16-alpine` Linux container via `psycopg2-binary 2.9.13`, `SQLAlchemy 2.1.10`)  
**Native Host PostgreSQL**: `postgresql-x64-19` (`psql (PostgreSQL) 19.0`) detected running on `127.0.0.1:5432`.

## 1. Validation Matrix

| Check | Status | Evidence & Notes |
|---|---|---|
| Native Windows PostgreSQL 19.0 discovery | **VERIFIED** | Service `postgresql-x64-19` `Running`; `pg_isready -h 127.0.0.1 -p 5432` -> `accepting connections`; `psql --version` -> `19.0`. |
| Native Windows PostgreSQL 19.0 auth login | **NOT TESTED** | Non-interactive `psql -w` returned `fe_sendauth: no password supplied` (superuser credentials not stored or requested; staging isolated to Docker PostgreSQL 16). |
| SQLAlchemy PostgreSQL dialect (`postgresql+psycopg2://`) | **VERIFIED** | Fixed bare `postgresql://` failure under SQLAlchemy `2.1.x` by specifying `postgresql+psycopg2://` in `packages/config/racemind_config/settings.py`. |
| Connection pooling configuration | **VERIFIED** | Configured `pool_pre_ping=True`, `pool_size=10`, `max_overflow=20`, `pool_recycle=1800` for PostgreSQL in `apps/api/src/database.py`. |
| Alembic `upgrade head` (base -> `7afefdf6c436`) | **VERIFIED** | All 8 migrations applied cleanly on fresh PostgreSQL `16.16` (`28` relations created including `alembic_version`). |
| Alembic schema parity (`alembic check`) | **VERIFIED** | `No new upgrade operations detected.` |
| Alembic `downgrade base` -> `upgrade head` -> `check` | **VERIFIED** | Fixed orphaned PostgreSQL `ENUM` types (`dataqualitystatus`, `ingestionstatus`) in `47f7a8dca0a9` and `36c397cdc2b5` `downgrade()`. Full round-trip passed with zero drift. |
| Foreign keys, constraints, JSON & timestamps | **VERIFIED** | Caught missing `Session` validation in `MonteCarloService.create_scenario` (which caused PostgreSQL `ForeignKeyViolation` instead of `404`); fixed and verified `404` + valid FK insert. |
| Full `pytest` suite against PostgreSQL `16.16` | **VERIFIED** | `TEST_DATABASE_URL=postgresql+psycopg2://... pytest tests/ --tb=short -q` -> **97 passed, 0 failed** (`18.08s`). |
| Backup & restore (`pg_dump -Fc` -> `pg_restore`) | **VERIFIED** | Backed up disposable `racemind_mig`, restored into fresh `racemind_restored`, verified `RESTORED_CHAMPIONSHIP_ROWS: 1`. |

## 2. Schema Inventory Verified in PostgreSQL (`28` tables)
`alembic_version`, `championships`, `circuits`, `constructors`, `data_sources`, `drivers`, `entries`, `entry_drivers`, `feature_sets`, `ingestion_jobs`, `laps`, `ml_models`, `monte_carlo_jobs`, `monte_carlo_scenarios`, `pit_stops`, `predictions`, `race_control`, `race_results`, `races`, `seasons`, `sessions`, `simulation_results`, `simulation_scenarios`, `stints`, `strategy_events`, `telemetry`, `users`, `weather_observations`.
