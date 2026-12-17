# RaceMind — Phase 26 Production Database & Recovery Plan

**Date:** 2026-12-17  
**Engine:** PostgreSQL `16` (`28` Alembic-managed tables verified up to `7afefdf6c436` `multi_championship`)  
**Runtime Constraint:** `apps/api` MUST remain deployed as a **single Uvicorn worker (`--workers 1`)** while WebSocket `connection_manager` state is process-local. Horizontal multi-worker scaling must **not** be enabled until shared state (e.g., Redis Pub/Sub) is implemented and tested.

---

## 1. Managed PostgreSQL 16 vs. Self-Hosted PostgreSQL 16

| Operational Dimension | Managed PostgreSQL 16 *(Recommended)* | Self-Hosted `postgres:16-alpine` (`docker-compose.production.yml`) |
|---|---|---|
| **Backup Frequency** | Automated daily snapshots + continuous WAL archiving (`PITR`) | Host cron executing `pg_dump -Fc` once every `24h` + manual dump prior to every deploy/migration |
| **Backup Retention** | Managed tier policy (proposed **`>= 7 days`**, extendable via periodic cold export) | Proposed **`>= 14 days`** encrypted backups on off-host object storage (e.g., DigitalOcean Spaces / S3) |
| **Encryption** | **In-transit:** Enforced `sslmode=require` (or `verify-full` with CA cert). **At-rest:** Provider AES-256 disk & backup encryption. | **In-transit:** Isolated internal Docker bridge (`racemind_internal`, zero exposed host `5432` port). **At-rest:** Host encrypted block volume + GPG/AES-encrypted backup uploads. |
| **Restore Verification** | Periodic quarterly restore test from provider snapshot/PITR to disposable staging instance + `alembic check` | Quarterly `pg_restore -d racemind_restored <dump>` into disposable PostgreSQL `16` container + `alembic check` (verified in Phase 24A) |
| **Proposed `RPO`** *(Requires Owner Approval)* | **`<= 5 minutes`** *(Proposal — WAL PITR)* | **`<= 24 hours`** *(Proposal — daily cron `pg_dump` window)* |
| **Proposed `RTO`** *(Requires Owner Approval)* | **`<= 30 minutes`** *(Proposal — provider snapshot/standby restore + `api` reconnect via `pool_pre_ping`)* | **`<= 60 minutes`** *(Proposal — container/volume reprovision + `pg_restore`)* |
| **Connection Pooling** | [`database.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/database.py) sets `pool_size=10`, `max_overflow=20` (`30` max connections from `--workers 1`), `pool_pre_ping=True`, `pool_recycle=1800`. **Sizing check:** Managed `1 GB` tiers may default to `max_connections` ~`25`–`40`; either use PgBouncer/connection pooler, raise `max_connections >= 50`, or tune `pool_size=5, max_overflow=10` before launch. | Same SQLAlchemy pool (`30` max connections) against container default `max_connections=100` (`70` connections headroom for `alembic`, `pg_dump`, admin sessions). |
| **Private Networking** | Private VPC subnet + trusted-source firewall allowlist scoped exclusively to the App VM private IP (`5432` closed to internet) | Docker private bridge `racemind_internal`; zero host `ports:` binding on `db` |
| **Monitoring** | Provider CPU, RAM, disk saturation (`>80%`), connection count alerts + API `/api/v1/ready` (`503` on DB failure) & `/api/v1/metrics` (`database_pool`) | Host VM disk/container alerts + `/api/v1/ready` + `/api/v1/metrics` (`database_pool`) |
| **Disaster Recovery** | Provider cross-region/snapshot restore (`HA` standby node available for `~$30/mo` if strict HA required) + off-host weekly `pg_dump` export | Reprovision Droplet, fetch off-host `pg_dump -Fc`, run `pg_restore`, verify row counts + `alembic check` |
| **Container CVE Posture** | **Eliminates** `postgres:16-alpine` `gosu` findings (`CVE-2025-68121` CRITICAL + `30` HIGH) from production runtime | Retains `postgres:16-alpine` (`69` findings, mitigated by network isolation and accepted in `APR-01`) |

---

## 2. Recommendation (Marked for Owner Approval `APR-08`)

1. Adopt **Managed PostgreSQL 16** inside private VPC (`sslmode=require`, restricted strictly to App VM IP), with `pool_size`/`max_connections` audited cleanly before cutover.
2. Approve proposed baseline targets (**Managed:** `RPO <= 5m`, `RTO <= 30m`, `>= 7d` PITR + monthly/quarterly restore drill; **Self-Hosted fallback:** `RPO <= 24h`, `RTO <= 60m`, `>= 14d` encrypted off-host dumps).
3. Enforce manual pre-upgrade `pg_dump` snapshots prior to running schema migrations on production.
