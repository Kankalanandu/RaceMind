# RaceMind — PostgreSQL Security Review (`Phase 22`)

**Date:** 2026-12-17  
**Image Audited:** `postgres:16-alpine` (`sha` / ID `32d89e53fae4`, `435 MB`, Alpine `3.25.1`, PostgreSQL `16.16`)

---

## 1. Image & Vulnerability Inspection

| Property | Observed Value | Assessment |
|---|---|---|
| **Base OS & Lifecycle** | Alpine Linux `3.25.1` (`EOSL: None`) | Supported upstream release |
| **PostgreSQL Engine Version** | `PostgreSQL 16.16 on x86_64-pc-linux-musl` | Current PostgreSQL 16 minor release; major version preserved |
| **Alpine OS CVEs** | `3` minor (`MEDIUM`/`LOW`) | **0 CRITICAL / 0 HIGH** in PostgreSQL server or Alpine core OS packages |
| **`/usr/local/bin/gosu` CVEs (`Go stdlib v1.24.6`)** | `1 CRITICAL` (`CVE-2025-68121`), `30 HIGH`, `31 MEDIUM`, `4 LOW` | Bundled upstream in Docker Hub's official `postgres:16-alpine` image (`stdlib v1.24.6`). `gosu` runs once at entrypoint to switch from `root` to the `postgres` UID; it does not listen on sockets, accept untrusted input, or initiate TLS connections (`CVE-2025-68121` affects Go `crypto/tls` session resumption). |
| **Network Exposure** | Internal Docker bridge `racemind_internal` only (`docker-compose.production.yml` & `docker-compose.yml` declare zero `ports:` on `db`) | Unreachable from host/public networks |
| **Authentication Method** | `scram-sha-256` (`POSTGRES_PASSWORD` required via `:?` syntax, validated non-default in `AppSettings`) | Verified in PostgreSQL container logs |
| **Image Size** | `435 MB` | Standard Alpine PostgreSQL 16 size |

**Classification of `postgres:16-alpine` `gosu` Findings:** **NOT EXPLOITABLE WITH EVIDENCE / ACCEPTED WITH EVIDENCE** for `v1.0.0` (exception expires upon upstream `postgres:16-alpine` image refresh compiled with Go `>= 1.24.13`/`1.26.x`, or when running Managed PostgreSQL in production instead of the self-hosted `db` container).

---

## 2. Functional & Recovery Verification (PostgreSQL `16.16`)

Executed via `run_pg_validation.ps1` and `verify_prod_compose_and_trivy.ps1`:
- **Fresh Initialization & Permissions:** Clean initialization with random runtime credentials and `scram-sha-256`.
- **Alembic Migrations:** `upgrade head -> check -> downgrade base -> upgrade head -> check` passed cleanly (`28` public tables, `No new upgrade operations detected.`).
- **Full Test Suite Against PostgreSQL `16.16`:** **`112 passed in 17.80s`** (with `PyJWT 2.15.1` migration applied).
- **Backup & Restore:** `pg_dump -Fc` + `createdb` + `pg_restore` verified (`RESTORED_CHAMPIONSHIP_ROWS: 1`).
- **Persistence & Connectivity:** Verified persistent volume retention across `--force-recreate db`, `/api/v1/ready` `503` on DB outage and automatic `200` recovery on DB restart.
