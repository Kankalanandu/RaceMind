# RaceMind — Phase 26 Production Infrastructure Decision Plan

**Date:** 2026-12-17  
**Application Footprint Requirement:**  
- **Compute:** `docker-compose.production.yml` (`web` `0.5 vCPU / 256 MB`, `api` `1.5 vCPU / 1536 MB` strictly at **`--workers 1`** for in-memory WebSocket state; `db` `1.0 vCPU / 1024 MB` if self-hosted). Minimum practical VM size: `2 vCPU / 4 GB RAM` (with Managed DB or light traffic `2 GB` swapless risk noted if running ML+DB together).
- **Database:** PostgreSQL `16` (`10–25 GB` SSD initial).
- **India Latency Target:** Low-latency India/APAC region.

> **Pricing Disclosure:** Unit rates below distinguish **confirmed published vendor list prices** (checked December 2026 via official DigitalOcean and AWS Mumbai references) from **estimated combined monthly totals** and **unverified tax/egress extras** (such as 18% GST on Indian cloud invoices, backups/egress beyond base quotas). **No cloud accounts or resources have been created.**

---

## 1. Grounded Provider Comparison

| Criterion | DigitalOcean — Bangalore (`BLR1`) *(Recommended)* | AWS — Mumbai (`ap-south-1`) | Alternative: Azure (`Central India`) / GCP (`asia-south1`) / Render-Railway (`Singapore`) |
|---|---|---|---|
| **Confirmed Unit Compute Rates** | Basic Droplet `2 GB / 1 vCPU` (50 GiB SSD): **`$12.00/mo`**; `2 GB / 2 vCPU` (60 GiB SSD): **`$18.00/mo`**; `4 GB / 2 vCPU` (80 GiB SSD): **`$24.00/mo`** | EC2 On-Demand (`ap-south-1`): `t3.small` (2 vCPU / 2 GiB): **`~$0.0224/hr` (`~$16.35/mo`)**; `t3.medium` (2 vCPU / 4 GiB): **`~$0.0448/hr` (`~$32.70/mo`)** | Azure `B1ms` PG ~`$18/mo` + ACA/VM; GCP `db-f1-micro` ~`$11/mo` + Cloud Run/GCE; Render `1 GB` PG `$19/mo` + Pro `$25/mo`; Railway `$5`–`$20/mo` base + usage |
| **Confirmed Unit Managed PostgreSQL 16 Rates** | Single-Node `1 GiB / 1 vCPU`: **`$15.00/mo`**; `2 GiB`: **`~$30.45/mo`**; `4 GiB`: **`~$60.90/mo`**; extra storage `$0.215/GiB-mo`; standby HA roughly doubles tier cost | RDS PostgreSQL Single-AZ (`ap-south-1`, compute only): `db.t4g.micro` (2 vCPU / 1 GiB): **`~$0.021/hr` (`~$15.33/mo`)**; `db.t4g.small` (2 vCPU / 2 GiB): **`~$0.042/hr` (`~$30.66/mo`)** + `gp3` storage **`~$0.115/GB-mo`** + backup overage | Managed Postgres available on all four; Render free PG expires in `30` days (`1 GB` paid `$19/mo` + `$0.30/GB-mo`) |
| **Estimated Monthly Total (4 GB App + Managed PG)** | **`~$39/mo` estimate** (`$24` Droplet + `$15` 1 GiB Managed PG; **`~$27/mo`** with `2 GB/1 vCPU` Droplet; **`~$12–$24/mo`** if self-hosted PG on single Droplet) | **`~$51–$85+/mo` estimate** (`~$32.70` `t3.medium` + `~$15.33`–`$30.66` RDS + EBS/gp3 volumes + ALB if used + 18% GST) | `~$25–$55+/mo` (Azure/GCP VM or container + small managed PG + GST); `~$25–$50/mo` (Render/Railway Singapore) |
| **Storage & Backups** | Pooled SSD (`50–80 GiB` included on Droplet) + Managed PG automated daily snapshots/PITR; VPC DB traffic free (`$0`) | EBS `gp3` billed separately (`~$0.08–$0.115/GB-mo`); RDS automated snapshots up to allocated DB size + Multi-AZ option | Persistent disks billed separately; serverless container tiers stateless without disk mounts |
| **TLS & Networking** | Host Caddy/Nginx ACME TLS (`$0`) on Droplet with DO Cloud Firewall (`$0`); VPC private DB | Security Groups + VPC + host TLS (`$0`) OR ACM + ALB (`~$16+/mo` extra) + NAT/egress charges | Managed ingress/TLS available on ACA/Cloud Run/Render/Railway |
| **Monitoring** | Built-in Droplet CPU/RAM/disk alerts & Managed DB metrics (`$0`) + external `/api/v1/ready` probe | CloudWatch metrics/alarms (free tier basic, extra custom metrics/logs billed) | Built-in dashboards/Cloud Monitoring; log retention varies |
| **Scaling Path** | Vertical Droplet resize; horizontal scale blocked intentionally at `api` until WebSocket state leaves process memory | Vertical EC2 resize, Multi-AZ RDS; horizontal scale likewise gated on distributed WebSocket pub/sub | Serverless auto-scale platforms (Cloud Run/ACA/Render) **conflict with `--workers 1` in-memory WS** unless pinned to `1` instance |
| **Operational Complexity** | **Low** — runs exact verified `docker-compose.production.yml` (`web` + `api` `--workers 1`) | **Medium-High** — IAM roles, VPC subnets, EBS/SG sizing, RDS credit monitoring | **Medium** (Azure/GCP IAM/networking) or **Region Penalty** (Render/Railway Singapore `~50–90ms` extra RTT vs India) |

---

## 2. Recommendation (Requires Owner Selection `APR-06`, `APR-07`)

**Primary Recommendation:** **DigitalOcean Bangalore (`BLR1`)** with a **`4 GB / 2 vCPU` Droplet (`$24/mo`) + `1 GiB` Single-Node Managed PostgreSQL 16 (`$15/mo`) = `~$39/mo` estimate** (plus off-host backup/snapshot/Spaces choices if needed).
- Why: Direct `BLR1` India latency, exact Compose compatibility (`--workers 1`), predictable billing without surprise NAT/RDS CPU credit charges, free VPC database bandwidth, and eliminates the self-hosted `postgres:16-alpine` `gosu` image from production.
- Minimum Budget Option (same region): Single `4 GB` Droplet running self-hosted `docker-compose.production.yml` (`~$24/mo` + Spaces backup storage) — accepts `postgres:16-alpine` `gosu` exception (`APR-01`) and manual restore scripts.
- Alternative Enterprise Cloud Option: **AWS Mumbai (`ap-south-1`)** `EC2 t3.medium` + `RDS PostgreSQL` if AWS ecosystem/Secrets Manager/IAM integration outweighs higher estimated cost (`~$51–$85+/mo` + GST).
