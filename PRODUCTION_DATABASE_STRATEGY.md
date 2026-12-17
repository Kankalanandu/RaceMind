# RaceMind — Production Database Strategy (`PostgreSQL 16`)

**Date:** 2026-12-17  
**Validated Engine:** PostgreSQL `16.16` (`postgres:16-alpine` on `28` Alembic-managed tables)  
**Driver / ORM:** SQLAlchemy `2.0+` (`postgresql+psycopg2://`) + Alembic `1.13+`

---

## 1. Architecture & Sizing Assumptions

- **Recommended Option:** **Managed PostgreSQL 16** (e.g., DigitalOcean Managed PostgreSQL `BLR1` Single-Node `1 GB RAM / 10–25 GB SSD` `$15/mo`, or AWS RDS `db.t4g.small`) located in the same private VPC/region as the `api` host.
- **Alternative Supported Option (Exact Staging Parity):** Self-hosted `postgres:16-alpine` container via [`docker-compose.production.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/infrastructure/docker/docker-compose.production.yml) on persistent volume `postgres_data` (`mem_limit: 1g`, `cpus: 1.0`).
- **Initial Sizing Assumptions (Subject to Live Workload Review):**
  - Core relational entities (`users`, `championships`, `seasons`, `races`, `sessions`, `drivers`, `entries`, `results`, `stints`, `pit_stops`, `ml_models`, `predictions`, `monte_carlo_*`) + high-cardinality telemetry (`laps`, `telemetry` samples, `weather_observations`).
  - `10–25 GB` SSD initial storage suffices for multiple seasons of Formula 1 sessions; telemetry ingestion grows fastest (`~10k–40k` rows per full-race telemetry backfill).

---

## 2. Connections, Pooling & Environment Isolation

- **SQLAlchemy Engine Configuration ([`database.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/database.py)):**
  - `pool_pre_ping=True` (verified automatic recovery after DB restart without restarting `api`)
  - `pool_size=10`, `max_overflow=20` (up to `30` concurrent connections from the single Uvicorn worker `--workers 1`)
  - `pool_recycle=1800` (30-minute connection rotation)
- **PostgreSQL `max_connections` Requirement:** Reserve at least `max_connections >= 50` (`30` API pool ceiling + `20` headroom for `alembic`, admin `psql`, `pg_dump`, and monitoring). On `1 GB` Managed PostgreSQL plans where default `max_connections` may be `25`–`40`, tune `pool_size`/`max_overflow` or size DB tier cleanly before cutover.
- **Environment Isolation:** Separate `racemind_prod` database, credentials (`POSTGRES_USER`, `POSTGRES_PASSWORD`), and backup bucket/volume from staging (`racemind_stg` / `test_racemind.db`).

---

## 3. Access Control & Encryption

- **Network Isolation:** Zero public `5432` port exposure (`docker-compose.production.yml` keeps `db` exclusively on `racemind_internal`; managed DB must restrict ingress to the App host security group/VPC IP only).
- **Least Privilege:** Application runtime role owns/uses `racemind_prod` schema rather than shared superuser across databases; `scram-sha-256` password authentication enforced (verified in Postgres `16.16`).
- **Encryption in Transit:** Enforce `sslmode=require` (or `verify-full` with provider CA bundle) when connecting over VPC/managed endpoints (`POSTGRES_HOST` outside private Docker bridge).
- **Encryption at Rest:** Managed PostgreSQL provider AES-256 disk encryption, OR LUKS/cloud volume encryption (e.g., encrypted EBS / DigitalOcean Block Storage) for self-hosted `postgres_data`.

---

## 4. Backup, Retention, Restore & Migration Governance

- **Automated Backups:**
  - *Managed PostgreSQL:* Daily automated snapshots + Point-in-Time Recovery (PITR WAL archiving) retained per provider tier (`>= 7 days`).
  - *Self-Hosted Compose:* Scheduled cron executing `pg_dump -Fc` to encrypted off-host object storage (`>= 14` daily backups + pre-release manual dump).
- **Verified Restore Procedure ([`FAILURE_RECOVERY_REPORT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/FAILURE_RECOVERY_REPORT.md)):**
  - Create clean target DB (`createdb`), restore with `pg_restore -U "$POSTGRES_USER" -d <target_db> backup.dump`, verify row counts and run `alembic check`.
  - **Restore Drill Cadence:** Execute quarterly restoration drill into a disposable staging DB to verify backup readability.
- **Migration Safety Strategy:**
  - Never run destructive unreviewed DDL blindly in production.
  - Before any release upgrade: (1) verify `alembic upgrade head` -> `alembic check` -> `alembic downgrade` on disposable PostgreSQL `16` (`run_pg_validation.ps1`); (2) take mandatory pre-upgrade `pg_dump -Fc` snapshot; (3) run `alembic upgrade head` cleanly during controlled rollout (`apps/api/Dockerfile` entrypoint runs `alembic upgrade head` on startup for single-node rollout; for managed shared DBs with zero-downtime rollouts, run `alembic upgrade head` as an explicit pre-switch step).

---

## 5. Proposed Recovery Objectives *(Proposals — Require User Approval)*

> **Note:** The targets below are **engineering proposals** requiring operator approval (not yet backed by a live SLA contract).

| Objective | Proposed Target (Managed PG) | Proposed Target (Single-Node Compose) | Mechanism |
|---|---|---|---|
| **RPO (Recovery Point Objective)** | **`<= 5 minutes`** *(Proposal)* | **`<= 24 hours`** *(Proposal — daily dump)* | Managed WAL PITR vs. daily `pg_dump -Fc` |
| **RTO (Recovery Time Objective)** | **`<= 30 minutes`** *(Proposal)* | **`<= 60 minutes`** *(Proposal)* | Automated failover / snapshot restore vs. VM volume rebuild + `pg_restore` |
