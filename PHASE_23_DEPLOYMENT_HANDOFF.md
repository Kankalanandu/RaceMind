# RaceMind — Phase 23 Production Deployment Handoff

**Date:** 2026-12-17  
**Target Code State:** `security/v1.0.0-remediation` (`2c7f40e` -> merge into `release/v1.0.0-prep` -> `master` -> immutable `v1.0.0` tag upon authorization)  
**Recommended Infrastructure (Pending Owner Authorization):** **DigitalOcean Bangalore (`BLR1`)** (`1x` Application Droplet + Managed PostgreSQL `16`)

> **Important:** Nothing in this handoff authorizes provisioning, billing, public DNS changes, or deployment. Execute only after all items in [`OWNER_RELEASE_APPROVAL_REGISTER.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/OWNER_RELEASE_APPROVAL_REGISTER.md) are approved.

---

## 1. Infrastructure & Sizing Specification

| Component | Recommended Configuration | Rationale |
|---|---|---|
| **Application Droplet (`BLR1`)** | Ubuntu 24.04 LTS, **`2 vCPU / 4 GB RAM / 80 GB NVMe`** (`$24/mo`; minimum viable `2 GB / 1 vCPU` at `$12/mo` if memory tight-tuned) | Matches `docker-compose.production.yml` (`1536m` API + `256m` Web + host TLS proxy + Docker headroom), `scikit-learn`/`NumPy` RAM spikes, and low India latency. |
| **Managed PostgreSQL (`BLR1`)** | **Managed PostgreSQL 16**, Single-Node (`1 GB RAM / 1 vCPU`, `$15/mo`) or HA (`2 GB`, `$30/mo`) in same DigitalOcean VPC | Eliminates self-hosted `postgres:16-alpine` `gosu` container maintenance, provides automated daily snapshots + PITR WAL backups, and private VPC isolation. *(Alternative: self-hosted `db` container in `docker-compose.production.yml` with `mem_limit: 1g`.)* |
| **API Concurrency Constraint** | **`--workers 1` (`uvicorn src.main:app --workers 1`)** | Mandatory for `v1.0.0` until `LiveConnectionManager`, `LiveEventBus`, and replay clocks move to external pub/sub. |

---

## 2. Networking, Firewall, Domain, DNS & TLS Plan

- **Private VPC Networking:** Place Droplet and Managed PostgreSQL inside the same DigitalOcean `BLR1` VPC. Configure PostgreSQL Trusted Sources to allow inbound TCP `5432` **exclusively** from the Application Droplet private VPC IP and require `sslmode=require`.
- **Cloud Firewall (Inbound Rules on Droplet):**
  - Allow TCP `443` (`HTTPS` / `WSS`) from `0.0.0.0/0, ::/0`
  - Allow TCP `80` (`HTTP` redirect + ACME HTTP-01 challenge) from `0.0.0.0/0, ::/0`
  - Allow TCP `22` (`SSH`, key-only auth) strictly from authorized operator admin IP(s)
  - **Deny** direct public access to `:8080`, `:8000`, and `:5432` (Compose `web` binds `127.0.0.1:8080`).
- **Domain & DNS:** Point an `A` (and optional `AAAA`) record for the owner's production hostname (e.g., `racemind.<domain>`) to the Droplet's Reserved IP / public IP; set matching `CORS_ORIGINS=["https://racemind.<domain>"]` and `TRUSTED_HOSTS=["racemind.<domain>","api","web"]`.
- **Edge TLS Reverse Proxy (Host Caddy or Host Nginx):**
  - Terminate TLS `1.2/1.3` with automated Let's Encrypt certificates and proxy `/` -> `http://127.0.0.1:8080` (preserving `Host`, `X-Real-IP`, `X-Forwarded-Proto`, and WebSocket `Upgrade` headers with `read_timeout >= 3600s`).
  - Inject `Strict-Transport-Security: max-age=31536000; includeSubDomains` (`HSTS`) and Content-Security-Policy (`CSP`) headers.
  - Apply edge rate limiting on `/api/v1/auth/login` and `/api/v1/auth/register` (`5 req/min`, burst `10` per IP) and restrict `/api/v1/metrics` & `/api/v1/live/ws-metrics` to localhost/admin IPs.

---

## 3. Secret Provisioning, Migration, Backup & Monitoring Plan

- **Secrets Outside Git:** Create `/etc/racemind/prod.env` on the Droplet (`chmod 0600`, owned by `root:root`) with freshly generated `SECRET_KEY` (`python3 -c "import secrets; print(secrets.token_hex(32))"`), `POSTGRES_PASSWORD` (matching Managed DB user), `CORS_ORIGINS`, `TRUSTED_HOSTS`, `RACEMIND_VERSION=v1.0.0`, and `ENVIRONMENT=production`, `DEBUG=false`.
- **Database Migration Plan:** Run `alembic upgrade head` against the clean `racemind_prod` database, followed by `alembic check` (`No new upgrade operations detected.`). Always take an on-demand snapshot / `pg_dump -Fc` before subsequent release upgrades.
- **Backup Strategy:** Managed PostgreSQL daily automated snapshots + WAL PITR (`>= 7` days retention), supplemented by quarterly `pg_restore` drill verification into a disposable DB. *(If using self-hosted Compose `db`, run daily cron `pg_dump -Fc` synced off-host to encrypted DigitalOcean Spaces.)*
- **Monitoring Setup:**
  - External uptime monitor polling `https://<domain>/api/v1/ready` every `60s` (`200` required; alert on `>= 2` consecutive non-`200` / `503`).
  - Host CPU (`>85%`), memory (`>85%`), disk (`>80%`), and Managed DB connection/CPU alerts via DigitalOcean Monitoring.
  - Container log rotation enforced via `json-file` (`max-size: "10m"`, `max-file: "5"`).

---

## 4. Controlled Deployment Sequence & Rollback

### Deployment Order
1. Provision Managed PostgreSQL `16` (`BLR1`) + Droplet (`BLR1`) + Reserved IP + Firewall + DNS `A` record.
2. Merge `security/v1.0.0-remediation` -> `release/v1.0.0-prep` -> `master`, verify remote GitHub Actions CI passes, create immutable annotated tag `v1.0.0` + versioned Docker images (`racemind-api:v1.0.0`, `racemind-web:v1.0.0`).
3. Populate `/etc/racemind/prod.env` (`0600`), validate Compose (`docker compose -f docker-compose.production.yml --env-file /etc/racemind/prod.env config --quiet`), start `api` + `web` (`up -d --wait`).
4. Verify `GET /api/v1/ready` (`200`), `GET /api/v1/docs` (`404`), admin login (`200`), RBAC (`401`/`403`), SPA `/`, and `WSS /ws/live` (`101`).

### Rollback Procedure
Follow [`ROLLBACK_GUIDE.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/ROLLBACK_GUIDE.md): capture pre-rollback `pg_dump -Fc`, stop `api` & `web` (never pass `-v`), set `RACEMIND_VERSION` back to the prior verified immutable image tag (`v1.0.0-rc1`), restore DB snapshot / run verified `alembic downgrade` only if DDL changed incompatibly, and restart via `up -d --wait`.
