# RaceMind — Phase 26 Production Security & Observability Readiness Audit

**Date:** 2026-12-17  
**Audited Codebase:** `release/v1.0.0-prep` (`dcb0df1aa4457238ebb2ca98bc611cd8a35761dc`)  
**Policy Rule:** Successful CI does **not** constitute production runtime security readiness. Every edge/host control below that lacks a live provisioned host remains **`OUTSTANDING`**.

---

## 1. Security & Observability Control Matrix (15 Required Controls)

| # | Control | Current Implementation Status | Verdict | Action Required Before Public Launch |
|---|---|---|---|---|
| 1 | **TLS 1.2 / 1.3** | Container `web` binds `127.0.0.1:8080` HTTP only ([`docker-compose.production.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/infrastructure/docker/docker-compose.production.yml)). No TLS edge proxy exists yet. | **OUTSTANDING** | Provision host Caddy (auto ACME) or Host Nginx + Certbot / Cloud LB terminating TLS 1.2/1.3 in front of `127.0.0.1:8080` once domain (`APR-09`) is set. |
| 2 | **HSTS (`Strict-Transport-Security`)** | Not emitted by [`nginx.conf`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/nginx.conf) (intentional while internal container serves plain HTTP behind TLS proxy). | **OUTSTANDING** | Add `Strict-Transport-Security: max-age=31536000; includeSubDomains` at TLS termination edge. |
| 3 | **CSP (`Content-Security-Policy`)** | `nginx.conf` sets `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-XSS-Protection`, **no CSP header yet**. | **OUTSTANDING** | Define & verify strict CSP compatible with Vite production bundle & `wss://` API/WS connections at Nginx/edge proxy. |
| 4 | **Authentication Rate Limiting** | No inbound FastAPI/Nginx rate limit on `/api/v1/auth/login` or `/api/v1/auth/register`. | **OUTSTANDING (CRITICAL PRE-LAUNCH)** | Enforce `limit_req_zone` (e.g. `5 req/min`, burst `10` per IP) at edge proxy on `/api/v1/auth/*` before exposing public registration/login. |
| 5 | **CORS** | `CORS_ORIGINS` strictly required (`:?`) in `docker-compose.production.yml`; wildcard blocked when configured cleanly in env. | **IMPLEMENTED (HOST CONFIG PENDING)** | Set `CORS_ORIGINS=["https://<domain>"]` & `TRUSTED_HOSTS=["<domain>","api","web"]` at provisioning. |
| 6 | **Metrics Endpoint Access Restrictions** | `/api/v1/metrics` and `/api/v1/live/ws-metrics` currently return runtime pool & WS counters without auth/IP restriction. | **OUTSTANDING** | Block public access / allowlist localhost or operator IPs on `/api/v1/metrics` & `/api/v1/live/ws-metrics` at edge proxy (keep `/api/v1/ready` & `/api/v1/health` probeable). |
| 7 | **Secret Management** | Runtime validates non-default `SECRET_KEY` (>=32 bytes) & `POSTGRES_PASSWORD`; `0` secrets tracked in Git. Production store undecided (`APR-10`). | **OUTSTANDING** | Choose & provision `/etc/racemind/prod.env` (`0600`) or Cloud Secret Manager; generate fresh high-entropy credentials off-repo. |
| 8 | **Database Network Isolation** | `docker-compose.production.yml` puts `db` on `racemind_internal` with zero host ports. Managed VPC rules not yet provisioned. | **DESIGNED / HOST SETUP PENDING** | Restrict Managed PG (`APR-08`) firewall exclusively to App host VPC private IP + `sslmode=require`. |
| 9 | **Structured Logging** | [`main.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/main.py) emits timestamped logs (`%(asctime)s %(levelname)s %(name)s %(message)s`); Compose caps `json-file` (`10m` x `5`). *(WS `?token=` query params appear in proxy access logs when query auth is used — prefer post-connect auth message where supported.)* | **IMPLEMENTED (LOG ROTATION READY)** | Confirm external log shipping/retention if regulatory audit retention >`50 MB` local rotation is needed. |
| 10 | **Request IDs** | [`RequestIDMiddleware`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/core/middleware.py) sets/propagates `X-Request-ID`, logs `method`, `path`, `status`, `duration`, `request_id`, and returns `request_id` on `500` errors. | **IMPLEMENTED** | Verify edge proxy preserves/forwards `X-Request-ID` cleanly. |
| 11 | **Application Health Monitoring** | `/api/v1/ready` (`200`/`503`) and `/api/v1/health` (`ok`/`degraded`) verified locally and in Compose; external monitor absent. | **OUTSTANDING (EXTERNAL MONITOR)** | Configure external HTTP uptime monitor polling `https://<domain>/api/v1/ready` every `60s` with owner alert routing. |
| 12 | **Disk & Database Alerts** | `database_pool` telemetry in `/api/v1/metrics`; cloud VM/DB threshold alerts not yet provisioned. | **OUTSTANDING** | Enable provider alerts (`>80%` disk/RAM/CPU/DB connections) during provisioning. |
| 13 | **Backup Monitoring** | Staging `pg_dump`/`pg_restore` tested; live scheduled backup failure alerts absent. | **OUTSTANDING** | Configure Managed PG snapshot notifications or off-host cron failure alerts + quarterly `pg_restore` checklist. |
| 14 | **Incident Response** | Alert contact destination, escalation owner, and live incident contact channel undecided. | **OUTSTANDING** | Designate primary operator alert destination & confirm triage steps before go-live. |
| 15 | **Rollback** | Rollback runbook ([`ROLLBACK_GUIDE.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/ROLLBACK_GUIDE.md)), pinned image tags, and staging DB recovery tested; live prod cutover rollback unexecuted. | **PARTIAL (STAGING TESTED / LIVE UNTESTED)** | Execute post-provision staging rollback drill on target host prior to public traffic. |

---

## 2. Preserved Accepted Container Vulnerabilities (`APR-01` Approved)

All accepted exceptions remain documented verbatim in [`SECURITY_FINDINGS_REGISTER.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/SECURITY_FINDINGS_REGISTER.md) and are **not** masked or marked fixed:
- **`racemind-api` (`debian:13.8`):** `57` upstream-unfixed Debian OS `HIGH` CVEs (`FixedVersion: none`) + `5` upstream `python:3.13-slim` base SBOM metadata `HIGH` entries (`PkgPath=None`). (`0 CRITICAL`, `pip-audit = 0`.)
- **`postgres:16-alpine`:** `CVE-2025-68121` (`CRITICAL`) + `30` `HIGH` findings in upstream `/usr/local/bin/gosu` (`Go v1.24.6`) — eliminated from production if Managed PostgreSQL 16 (`APR-08`) is selected.
- **`racemind-web` & `npm audit`:** `0` Trivy vulnerabilities; `0` npm vulnerabilities.
