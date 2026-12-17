# RaceMind — Production Rollback Guide

**Baseline Rollback Target:** `v1.0.0-rc1` (`cf5974e`)  
**Scope:** Application containers, Git source state, Alembic schema migrations, and PostgreSQL persistent volumes

---

## 1. Pre-Rollback Decision Criteria

Initiate rollback if post-deployment checks fail any of:
- `GET http://<host>:${WEB_PORT:-8080}/api/v1/ready` fails to return HTTP `200` (`"status": "ready"`).
- Authenticated smoke tests (`/api/v1/auth/login`, `/ws/live`, or core read endpoints) return unexpected `5xx` errors or broken schema contracts.
- Critical frontend asset failure (`GET /` non-`200` or JS runtime failure).

---

## 2. Database Backup Before Changing State (Mandatory)

Always capture a binary snapshot of the live database before rolling back code or migrations:

```bash
docker compose --env-file .env -f infrastructure/docker/docker-compose.yml exec -T db \
  pg_dump -U "$POSTGRES_USER" -Fc -d "$POSTGRES_DB" > "pre_rollback_$(date +%Y%m%d_%H%M%S).dump"
```

---

## 3. Application & Git Code Rollback (`v1.0.0-rc1` / Prior Release)

1. **Stop running application containers (preserve `postgres_data` volume — NEVER pass `-v`):**
   ```bash
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml stop api web
   ```
2. **Checkout prior verified release tag / commit (without rewriting history):**
   ```bash
   git checkout v1.0.0-rc1
   ```
3. **If rolling back across an incompatible schema migration** *(only when the prior code revision cannot run against `head`)*, downgrade Alembic carefully using the *target release's* revision or restore the pre-upgrade dump:
   ```bash
   # Option A — Restore pre-deployment pg_dump into clean target DB (safest for data fidelity):
   # docker compose --env-file .env -f infrastructure/docker/docker-compose.yml exec -T db pg_restore --clean --if-exists -U "$POSTGRES_USER" -d "$POSTGRES_DB" < pre_upgrade_backup.dump

   # Option B — Alembic downgrade (verified on PostgreSQL 16):
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml run --rm --no-deps api alembic downgrade <target_revision>
   ```
4. **Rebuild and restart services:**
   ```bash
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml up -d --build --wait
   ```

---

## 4. Post-Rollback Verification

1. Confirm container health:
   ```bash
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml ps
   ```
2. Verify `/api/v1/ready` (`200` JSON with `"database": "healthy"`), `/api/v1/health` (`200`), and frontend `/` (`200`).
3. Inspect logs for unexpected tracebacks:
   ```bash
   docker compose --env-file .env -f infrastructure/docker/docker-compose.yml logs --tail 50 api web db
   ```
