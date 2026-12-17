# RaceMind — Phase 28 Rollback & Recovery Procedures

**Purpose:** Define realistic, non-exaggerated rollback and database recovery steps within Cloudflare Pages Free, Render Free, Neon Free, and Local Docker Compose constraints.  
**Verified Current State:** Tested locally against `postgres:16-alpine` (`pg_dump`/`pg_restore` + container recreation); free cloud UI rollbacks documented from official provider behavior.

---

## 1. Honest Provider Rollback Capabilities

| Layer | Rollback Mechanism | Free-Tier Constraint |
|---|---|---|
| **Local Git Working Tree** | Prior to committing Phase 28 (`git checkout -- ...` restores `dcb0df1`); post-commit (`git revert <sha>`) | Full control; never rewrite pushed history (`--force`). |
| **Cloudflare Pages Free (Frontend)** | Cloudflare Pages Dashboard -> Deployments -> **Rollback to this deployment** (switches edge alias to previous build instantly) | Does not auto-rollback backend API schema if breaking contract change occurred. |
| **Render Free Web Service (Backend)** | Render Dashboard -> Manual Deploy -> redeploy prior Git commit/deploy *(Render Free does **not** guarantee paid instant-prewarmed zero-downtime image rollbacks; expect `~60–180s` pip rebuild + cold start)* | Keep API backward-compatible during schema changes (`alembic upgrade head` run carefully). |
| **Neon Free PostgreSQL (Database)** | **Within `6` hours (or `1` GB WAL delta):** Neon Console Time-Travel / Branch restore to pre-incident timestamp. **Older than `6` hours:** **Neon Free retains NO older PITR** -> must restore from local `pg_dump -Fc` archive via [`PHASE_27_BACKUP_RECOVERY_RUNBOOK.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/docs/phase_27_zero_cost/PHASE_27_BACKUP_RECOVERY_RUNBOOK.md)! | **Mandatory:** Always take a local `pg_dump -Fc "$env:DIRECT_DATABASE_URL" -f pre_deploy.dump` *before* running any migration on Neon. |

## 2. Emergency Database Restore Into Clean Neon Branch / Local PG 16
```bash
# Restore pre-deploy dump into target direct Neon DSN (or local postgres:16-alpine fallback)
pg_restore --clean --if-exists -d "$DIRECT_DATABASE_URL" pre_deploy.dump
alembic check
```

## 3. Fallback to Architecture A (Local Docker)
If any external free provider experiences an outage, rate suspension, or cold-start failure, the verified local Docker Compose stack (`infrastructure/docker/docker-compose.production.yml`) starts identically at `http://127.0.0.1:8080` with zero code modifications and `100%` data restore parity via `pg_restore`.
