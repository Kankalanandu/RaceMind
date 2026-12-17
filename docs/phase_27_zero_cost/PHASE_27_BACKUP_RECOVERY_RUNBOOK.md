# RaceMind — Phase 27 Zero-Cost Backup & Recovery Runbook

**Planning Targets (Validated via Local Drills; Not Cloud SLA Guarantees):**
- **RPO:** `<= 24 hours` (daily automated/scheduled local `pg_dump -Fc` snapshot + mandatory pre-migration manual snapshot)
- **RTO:** `<= 4 hours` (container/volume recovery + `pg_restore` + `alembic check`)

---

## 1. Free-Tier Database Backup Realities

- **Local `postgres:16-alpine` (Primary):** Unlimited backup retention bounded only by local SSD space (`postgres_data` volume + host backup folder).
- **Neon Free (`1 GB`):** Instant restore history window is **only `6 hours`** (`1 GB` max history). It does **not** satisfy a `24h` multi-day recovery policy alone.
- **Supabase Free (`500 MB`):** **Zero automated backups / zero PITR** on Free tier + `7-day` inactivity pause.
- **Therefore:** Authoritative backups under **both** Architecture A and Architecture B **must** rely on local `pg_dump -Fc` exports + periodic offline/external encrypted secondary copies (e.g., encrypted USB drive or personal private archive — **never commit `.dump` files to Git**!).

---

## 2. Backup Procedure (`pg_dump -Fc`)

Create a local backup directory outside the Git repository (e.g., `C:\racemind\backups`):
```powershell
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
docker compose -f infrastructure/docker/docker-compose.production.yml --env-file C:\racemind\local_prod.env exec -T db `
  pg_dump -U racemind -Fc -d racemind_prod > "C:\racemind\backups\racemind_$stamp.dump"
```
*(If backing up Neon Free externally over SSL, run local `pg_dump -Fc "$env:DATABASE_URL" -f "racemind_$stamp.dump"`.)*

### Verify Backup Integrity Immediately
```powershell
# Inspect archive table of contents without modifying live DB
docker compose -f infrastructure/docker/docker-compose.production.yml --env-file C:\racemind\local_prod.env exec -T db `
  sh -c "cat > /tmp/check.dump && pg_restore -l /tmp/check.dump | head -n 25 && rm -f /tmp/check.dump" < "C:\racemind\backups\racemind_$stamp.dump"
```

### Backup Rotation (`>= 14` Daily Backups Retained Locally)
Keep the latest `14` daily backups + manual pre-migration snapshots; purge older dumps automatically via a scheduled OS task (Windows Task Scheduler / cron) and copy weekly encrypted archives (`gpg -c` or 7-Zip AES-256) to secondary offline media.

---

## 3. Restore Verification & Disaster Recovery Procedure (`pg_restore`)

### Step 1: Test Restore Into Disposable Verification Database (Non-Destructive Drill)
```bash
# Inside db container: create isolated verification DB
docker exec <db_container> psql -U racemind -d postgres -c "CREATE DATABASE racemind_restore_test;"
docker cp C:\racemind\backups\racemind_YYYYMMDD_HHMMSS.dump <db_container>:/tmp/restore.dump
docker exec <db_container> pg_restore -U racemind -d racemind_restore_test /tmp/restore.dump
docker exec <db_container> psql -U racemind -d racemind_restore_test -c "\dt"
docker exec <db_container> psql -U racemind -d racemind_restore_test -tAc "SELECT count(*) FROM championships;"
docker exec <db_container> psql -U racemind -d racemind_restore_test -tAc "SELECT version_num FROM alembic_version;"
# Clean up verification DB when done:
docker exec <db_container> psql -U racemind -d postgres -c "DROP DATABASE racemind_restore_test;"
```

### Step 2: Full Production Disaster Recovery
1. Recreate healthy `db` container (`docker compose up -d db --wait`) with clean target database `racemind_prod`.
2. Stop `api` temporarily (`docker compose stop api`) to prevent partial writes during restore.
3. Run `pg_restore --clean --if-exists -U racemind -d racemind_prod /tmp/restore.dump` (or restore into freshly created empty DB).
4. Start `api` (`docker compose up -d api --wait`), then verify schema parity (`docker compose exec -T api alembic check`), readiness (`/api/v1/ready` -> `200`), and record counts.
