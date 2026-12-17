# RaceMind — Phase 24 Production Deployment Decision Register

**Date:** 2026-12-17  
**Reference Architecture:** [`PHASE_23_DEPLOYMENT_HANDOFF.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/PHASE_23_DEPLOYMENT_HANDOFF.md) & [`HOSTING_PROVIDER_COMPARISON.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/HOSTING_PROVIDER_COMPARISON.md)

> **Governance Rule:** DigitalOcean `BLR1` and proposed SLA numbers are engineering recommendations only — every row below stays `PENDING` until explicitly selected/confirmed by the owner.

| # | Decision Area | Recommended / Prepared Option | Alternative Options Documented | Owner Status | Explicit Input Required |
|---|---|---|---|---|---|
| 1 | **Hosting Provider & Region** | DigitalOcean — Bangalore (`BLR1`) | AWS Mumbai (`ap-south-1`), Azure (`Central India`), GCP (`asia-south1`), Render/Railway (Singapore) | **`PENDING`** | Name approved cloud provider & region. |
| 2 | **Monthly Hosting Budget** | `~$27–$39/mo` (`2 GB`/`4 GB` Droplet + `$15/mo` Managed PG) | `~$12–$24/mo` (Single-Droplet Compose); `~$45–$85/mo` (AWS EC2 + RDS + GST) | **`PENDING`** | Confirm monthly budget cap & billing profile. |
| 3 | **Managed vs. Self-Hosted PostgreSQL** | **Managed PostgreSQL 16** (VPC private, removes `postgres:16-alpine` `gosu` container) | Self-hosted `postgres:16-alpine` (`docker-compose.production.yml` `db`) | **`PENDING`** | Choose Managed PostgreSQL 16 or Self-Hosted Compose `db`. |
| 4 | **Database Backup Strategy** | Managed daily snapshots + WAL PITR (`>= 7` days) + quarterly `pg_restore` drill | Self-hosted daily cron `pg_dump -Fc` to encrypted DigitalOcean Spaces/S3 (`>= 14` days retention) | **`PENDING`** | Approve backup schedule, storage target, and retention window. |
| 5 | **Recovery Point Objective (`RPO`)** | Proposal: `<= 5 minutes` (Managed PITR) / `<= 24 hours` (daily dump) | Custom stricter/relaxed window per budget | **`PENDING`** | Approve formal `RPO` target. |
| 6 | **Recovery Time Objective (`RTO`)** | Proposal: `<= 30 minutes` (Managed) / `<= 60 minutes` (Compose restore) | Multi-AZ HA standby (`+$15/mo` DO HA DB) for faster failover | **`PENDING`** | Approve formal `RTO` target. |
| 7 | **Production Domain** | Unassigned (requires owner domain; sets `CORS_ORIGINS` & `TRUSTED_HOSTS`) | Subdomain (e.g. `racemind.<owner-domain>`) | **`PENDING`** | Supply exact production FQDN. |
| 8 | **DNS Management** | Owner registrar / Cloudflare / DigitalOcean DNS (`A` + optional `AAAA`) | Any provider controlled by owner | **`PENDING`** | Identify DNS provider & record owner. |
| 9 | **Secret-Management Method** | Out-of-tree host env file (`/etc/racemind/prod.env`, `chmod 0600`, root-owned) | Cloud Secrets Manager (AWS/GCP/Azure) + GitHub Environments secrets | **`PENDING`** | Select secret storage & rotation owner. |
| 10 | **Monitoring & Alerting Provider** | External HTTP probe on `https://<domain>/api/v1/ready` + DigitalOcean CPU/RAM/disk/DB alerts + `json-file` log rotation | Managed APM / Prometheus + Grafana (deferred post-`v1.0.0`) | **`PENDING`** | Choose uptime monitor & alert contact channel (email/Slack/PagerDuty). |
| 11 | **TLS Termination & Certificate Renewal** | Host Caddy (auto Let's Encrypt ACME) or Host Nginx + Certbot forwarding to `127.0.0.1:8080`, enforcing TLS 1.2/1.3, HSTS, CSP, `/api/v1/auth/*` rate limiting, `/api/v1/metrics` IP restriction | Cloud Load Balancer TLS termination + ACM/Cloudflare proxy | **`PENDING`** | Approve edge TLS proxy pattern & maintenance owner. |
| 12 | **Production Deployment Authorization** | Held until Gates 1–11 pass & live smoke checks succeed | — | **`PENDING`** | Explicit written go-live authorization after staging/remote CI pass. |
