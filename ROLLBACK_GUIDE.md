# RaceMind — Production Rollback Guide

**Baseline Rollback Target:** `v1.0.0-rc1` (`cf5974e`) or prior verified immutable `RACEMIND_VERSION` image tag  
**Scope:** Versioned containers ([`docker-compose.production.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/infrastructure/docker/docker-compose.production.yml)), Git source state, Alembic migrations, and PostgreSQL persistent data

---

## 1. Pre-Rollback Decision Triggers

Initiate rollback immediately if post-deployment checks fail any of:
- `GET http://127.0.0.1:${WEB_PORT:-8080}/api/v1/ready` fails to return HTTP `200` (`"status": "ready"`).
- Sustained HTTP `5xx` responses (`error_rate_pct` elevated on `/api/v1/metrics`), broken auth/RBAC, or `WS /ws/live` failure.
- Migration error during `alembic upgrade head` or unexpected schema drift.
- Critical frontend asset failure (`GET /` non-`200` or runtime console failure).

---

## 2. Database Backup Before Changing State (Mandatory)

Always capture a binary snapshot of the live database before rolling back code or migrations:

```bash
docker compose --env-file /etc/racemind/prod.env -f infrastructure/docker/docker-compose.production.yml exec -T db \
  pg_dump -U "$POSTGRES_USER" -Fc -d "$POSTGRES_DB" > "pre_rollback_$(date +%Y%m%d_%H%M%S).dump"
```

---

## 3. Application & Git Code Rollback (Immutable Version Tag)

1. **Stop running application containers (preserve `postgres_data` volume — NEVER pass `-v`):**
   ```bash
   docker compose --env-file /etc/racemind/prod.env -f infrastructure/docker/docker-compose.production.yml stop api web
   ```
2. **Checkout prior verified release tag / commit (without rewriting history):**
   ```bash
   git checkout v1.0.0-rc1
   ```
3. **Update `RACEMIND_VERSION` in `/etc/racemind/prod.env`** to the prior verified immutable image tag (never rely on bare `latest`).
4. **If rolling back across an incompatible schema migration** *(only when the prior code revision cannot run against `head`)*, restore the pre-deployment `pg_dump` or run verified `alembic downgrade`:
   ```bash
   # Option A — Restore pre-deployment pg_dump into clean target DB (safest for data fidelity):
   # docker compose --env-file /etc/racemind/prod.env -f infrastructure/docker/docker-compose.production.yml exec -T db \
   #   pg_restore --clean --if-exists -U "$POSTGRES_USER" -d "$POSTGRES_DB" < pre_deploy_backup.dump

   # Option B — Alembic downgrade (verified downgrade path on PostgreSQL 16):
   docker compose --env-file /etc/racemind/prod.env -f infrastructure/docker/docker-compose.production.yml run --rm --no-deps api alembic downgrade <target_revision>
   ```
5. **Restart services against the prior verified image version (or rebuild from checked-out tag):**
   ```bash
   docker compose --env-file /etc/racemind/prod.env -f infrastructure/docker/docker-compose.production.yml up -d --wait
   ```

---

## 4. Post-Rollback Verification

1. Confirm container health:
   ```bash
   docker compose --env-file /etc/racemind/prod.env -f infrastructure/docker/docker-compose.production.yml ps
   ```
2. Verify `/api/v1/ready` (`200`), `/api/v1/health` (`200`), `/api/v1/docs` (`404`), and frontend `/`.
3. Inspect logs for unexpected tracebacks (`X-Request-ID` correlated):
   ```bash
   docker compose --env-file /etc/racemind/prod.env -f infrastructure/docker/docker-compose.production.yml logs --tail 50 api web db
   ```
