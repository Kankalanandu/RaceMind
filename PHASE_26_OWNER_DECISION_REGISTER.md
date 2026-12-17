# RaceMind — Phase 26 Owner Decision Register

**Date:** 2026-12-17  
**Repository:** `https://github.com/Kankalanandu/RaceMind`  
**Verified Release Branch (`origin/release/v1.0.0-prep`):** `dcb0df1aa4457238ebb2ca98bc611cd8a35761dc`  
**Verified Remote CI Run:** [`50033689452`](https://github.com/Kankalanandu/RaceMind/actions/runs/50033689452) (`success` across all 4 jobs)  
**Default Branch (`origin/main`):** `bf9fb288306c2a0d47b09f552218f9dedfc28313` (untouched)  
**Preserved Tag:** `v1.0.0-rc1` (`cf5974e62f2c93852d5c94033d0e27df42d724d4`, local)

> **Governance Rule:** Decisions marked `PENDING OWNER` remain unapproved until the owner provides an explicit decision in writing.

---

## Decisions Required from Owner

| Decision ID | Category | Proposed Recommendation | Alternatives / Scope | Current Status |
|---|---|---|---|---|
| `DEC-26-01` | **Default Branch Integration (`origin/main`)** | **Strategy B:** Create temporary integration branch from `release/v1.0.0-prep`, merge `origin/main` (`bf9fb28`) with `--allow-unrelated-histories -X ours`, validate CI on PR into `main`, then merge cleanly with `main` branch protection enabled. | **Strategy A** (leave `main` untouched for now) or **Strategy C** (switch GitHub default branch to `release/v1.0.0-prep` while keeping legacy `main`). | **`PENDING OWNER`** |
| `DEC-26-02` | **Hosting Provider & Region (`APR-06`)** | **DigitalOcean Bangalore (`BLR1`)** (`4 GB / 2 vCPU` Droplet). | AWS Mumbai (`ap-south-1`), Azure (`Central India`), GCP (`asia-south1`), Render/Railway (`Singapore`). | **`PENDING OWNER`** |
| `DEC-26-03` | **Monthly Hosting Budget (`APR-07`)** | **`~$39/mo` estimate** (`$24` Droplet + `$15` Managed PG `1 GB`), or **`~$27/mo`** (`2 GB` Droplet + `$15` Managed PG), or **`~$24/mo`** single-Droplet Compose. | AWS Mumbai equivalent **`~$51–$85+/mo`** (+ 18% GST). | **`PENDING OWNER`** |
| `DEC-26-04` | **Database Strategy & `RPO`/`RTO` (`APR-08`)** | **Managed PostgreSQL 16** (`RPO <= 5m`, `RTO <= 30m` proposals, `>= 7d` PITR, VPC-private `sslmode=require`, removes `postgres:16-alpine` `gosu` container). | Self-hosted `postgres:16-alpine` (`docker-compose.production.yml` + off-host cron `pg_dump -Fc`, `RPO <= 24h`, `RTO <= 60m` proposals). | **`PENDING OWNER`** |
| `DEC-26-05` | **Production Domain, DNS & Edge Controls (`APR-09`)** | Supply owned domain FQDN + DNS control; approve Caddy/Nginx TLS 1.2/1.3, HSTS, CSP, `/api/v1/auth/*` rate limiting, `/api/v1/metrics` IP restriction. | Subdomain / Cloudflare / Managed LB TLS termination. | **`PENDING OWNER`** |
| `DEC-26-06` | **Secret Management & Monitoring Destination (`APR-10`)** | Out-of-tree `/etc/racemind/prod.env` (`0600`) + external `/api/v1/ready` probe + DO host/DB alerts + incident contact channel. | Cloud Secrets Manager (AWS/GCP/Azure) + Prometheus/APM post-launch. | **`PENDING OWNER`** |
| `DEC-26-07` | **Immutable `v1.0.0` Tag & Public Launch (`APR-11`, `APR-12`)** | Deferred until `DEC-26-01`..`DEC-26-06` complete, live staging smoke/rollback drill passes on target host, and owner grants explicit final go-live sign-off. | Remain on pre-launch staging / local verification until ready. | **`PENDING OWNER (HELD)`** |
