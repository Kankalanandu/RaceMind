# RaceMind — Phase 24 Owner Decision & Security Exception Report

**Date:** 2026-12-17  
**Security Branch:** `security/v1.0.0-remediation` (`d4cdb94` + updated `.github/workflows/ci.yml` & Phase 24 governance docs)  
**Release Preparation Branch:** `release/v1.0.0-prep` (`a6c68ef`)  
**Preserved Candidate Tag:** `v1.0.0-rc1` (`cf5974e`)  
**Governance Verdict:** **C. RELEASE BLOCKED — OWNER DECISIONS REQUIRED**

> **Strict Rule Applied:** Zero owner responses have been provided at this gate. No unanswered item has been converted into an approval or inferred from prior technical work.

---

## 1. Owner Approval Register Audit (`OWNER_RELEASE_APPROVAL_REGISTER.md`)

All statuses strictly use `{PENDING, APPROVED, REJECTED, NOT_APPLICABLE, BLOCKED}`:

| Approval ID | Decision Required | Current Status | Evidence Required | Owner Response | Blocking Scope |
|---|---|---|---|---|---|
| `APR-01` | Acceptance of remaining Backend API (`57` Debian `13.8` HIGH + `5` SBOM metadata HIGH) & PostgreSQL (`CVE-2025-68121` + `30` `gosu` HIGH) exceptions | **`PENDING`** | Explicit written owner acknowledgment of exception scope, runtime controls, and reassessment condition in `SECURITY_FINDINGS_REGISTER.md`. | *None received* | Blocks release acceptance & public deployment |
| `APR-02` | Authorize fast-forward merge (`security/v1.0.0-remediation` -> `release/v1.0.0-prep`) | **`PENDING`** | Explicit owner instruction to run fast-forward merge (`release/v1.0.0-prep` @ `a6c68ef` <- `security/v1.0.0-remediation`). | *None received* | **Blocks integration** & downstream release tag |
| `APR-03` | Supply GitHub repository URL (`origin`) | **`PENDING`** | Empty GitHub repository created by owner & URL supplied (`https://...` or SSH). | *None received* | **Blocks remote Git config & remote CI** |
| `APR-04` | Authorize adding Git remote (`git remote add origin <URL>`) | **`PENDING`** | Explicit owner authorization after reviewing repository URL. | *None received* | **Blocks remote Git config & remote CI** |
| `APR-05` | Authorize pushing approved branches (`master`, `release/v1.0.0-prep`, `v1.0.0-rc1`) | **`PENDING`** | Explicit owner push authorization + local SSH/credential setup. | *None received* | **Blocks remote CI** |
| `APR-06` | Confirm hosting provider & region (`DigitalOcean BLR1` recommended) | **`PENDING`** | Explicit selection from `HOSTING_PROVIDER_COMPARISON.md` (`DigitalOcean BLR1`, `AWS ap-south-1`, `Azure Central India`, etc.). | *None received* | **Blocks infrastructure provisioning & deployment** |
| `APR-07` | Confirm monthly hosting budget | **`PENDING`** | Approved monthly spending ceiling (e.g., `$12–$39/mo` DigitalOcean BLR1 vs AWS). | *None received* | **Blocks infrastructure provisioning & deployment** |
| `APR-08` | Decide Managed PostgreSQL 16 vs. Self-Hosted `postgres:16-alpine` & approve `RPO`/`RTO` proposals | **`PENDING`** | Explicit choice of Managed PG vs Compose `db` + sign-off on proposed `RPO`/`RTO` targets. | *None received* | **Blocks infrastructure provisioning & deployment** |
| `APR-09` | Provide production domain name & DNS management plan | **`PENDING`** | Owned domain name + DNS `A`/`AAAA` record target for `CORS_ORIGINS`, `TRUSTED_HOSTS`, TLS. | *None received* | **Blocks TLS provisioning & public deployment** |
| `APR-10` | Confirm production secret-management method | **`PENDING`** | Approval of out-of-tree `/etc/racemind/prod.env` (`0600`) or cloud Secret Manager (`AWS`/`GCP`/`Azure`). | *None received* | **Blocks infrastructure provisioning & deployment** |
| `APR-11` | Authorize creating immutable `v1.0.0` release tag | **`PENDING`** | Remote CI passing + explicit owner approval after `APR-01`..`APR-05`. | *None received* | **Blocks formal release tagging** |
| `APR-12` | Authorize public production deployment | **`PENDING`** | All prior gates (`APR-01`..`APR-11`, live infra, TLS, DB backup, monitoring) verified + explicit go-live sign-off. | *None received* | **Blocks public deployment** |

---

## 2. Security Exception Review (Remaining Findings Requiring Owner Acceptance)

All exceptions below remain **`PENDING` owner acceptance**. None are suppressed or removed from reports.

> **Architectural Clarification:** Selecting **Managed PostgreSQL 16** removes the self-hosted `postgres:16-alpine` (`gosu`) container image findings from production, but **does not** remove the `racemind-api` Debian `13.8` OS findings (and introduces cloud database configuration responsibilities: VPC ingress, TLS `sslmode=require`, least-privilege DB roles, backups, and restore testing).

| Finding / CVE ID(s) | Affected Component | Severity | Fix Available | Runtime Exposure | Existing Mitigation | Evidence Supporting Assessment | Residual Risk | Proposed Owner Decision |
|---|---|---|---|---|---|---|---|---|
| `CVE-2026-76642`, `78408`, `78409`, `78410` (36 pkg-CVE entries) | `racemind-api` (`debian:13.8` — `util-linux`, `bsdutils`, `libblkid1`, `liblastlog2-2`, `libmount1`, `libsmartcols1`, `libuuid1`, `login`, `mount`) | **HIGH** | **No** (`FixedVersion: ""` upstream) | Container runs `exec uvicorn` as unprivileged `USER racemind` (`uid=999`, `/sbin/nologin`); mount/partition/login CLI tools are never executed by HTTP/WS handlers. | Non-root `racemind`, no `SYS_ADMIN`/privileged container capabilities, no shell endpoints. | Trivy `v0.77.0` DB `v2` (`p23_api.json`) confirms `FixedVersion = ""` across `2.41.5-0+deb13u1`; `apps/api/Dockerfile` runs `apt-get upgrade -y`. | Low operational risk in unprivileged single-purpose container unless local privilege-escalation / container escape chain emerges. | **PENDING** — Propose temporary acceptance until Debian `13` upstream releases fixes (weekly re-scan). |
| `CVE-2026-12064`, `8458` (4 entries) | `racemind-api` (`curl`, `libcurl4t64` `8.14.1-2+deb13u7`) | **HIGH** | **No** (`FixedVersion: ""` upstream) | `curl` executes only as a local Docker `HEALTHCHECK` against `http://127.0.0.1:8000/api/v1/ready`; external API requests use Python `httpx`. | No user-controlled URLs passed to `curl`/`libcurl`. | Checked `apps/api/` (`httpx` used exclusively in `openf1.py` and tests); `Dockerfile` `HEALTHCHECK` targets static loopback URL. | Minimal while `curl` only probes static localhost readiness endpoint. | **PENDING** — Propose acceptance until Debian `13` upstream patch. |
| `CVE-2026-119373`, `119374`, `119379`, `119586` (4 entries) | `racemind-api` (`libsqlite3-0` `3.46.1-7+deb13u2`) | **HIGH** | **No** (`FixedVersion: ""` upstream) | Staging/production enforce PostgreSQL `16` (`psycopg2`), not SQLite; `libsqlite3` is never fed arbitrary user SQL. | `ENVIRONMENT=staging/production` forces `postgresql+psycopg2://` in `settings.py`; SQL injection blocked by SQLAlchemy ORM / research metric whitelist. | `packages/config/racemind_config/settings.py` lines `48-55`; `test_research.py` SQL injection tests. | Very low in PostgreSQL production runtime. | **PENDING** — Propose acceptance until Debian `13` upstream patch. |
| `CVE-2026-137717` (`krb5` x4), `CVE-2025-69720` (`ncurses` x4), `CVE-2026-16742` (`systemd` x2), `CVE-2026-91094` (`dpkg`), `CVE-2026-54369` (`libacl1`), `CVE-2026-9538` (`perl-base`) (13 entries) | `racemind-api` (`debian:13.8` base OS libraries) | **HIGH** | **No** (`FixedVersion: ""` upstream) | Kerberos auth, TTY curses UI, systemd init, `dpkg`, and Perl are unused by FastAPI/Uvicorn runtime. | Non-root user (`uid=999`), minimal `runner` stage without compilers (`build-essential` stripped). | `apps/api/Dockerfile` multi-stage runner uses `uvicorn src.main:app` with no TTY/Kerberos/runtime `dpkg`. | Low latent OS library surface; tracked for future base rebuilds. | **PENDING** — Propose acceptance until Debian `13` upstream patches. |
| `CVE-2025-47273`, `CVE-2026-97687`, `97689`, `114613`, `GHSA-6v7p-g79w-8964` (`+ 3` MED/LOW) | `racemind-api` (`python:3.13-slim` upstream SBOM metadata: `setuptools 70.3.0`, `urllib3 2.7.0`, `msgpack 1.1.2` with `PkgPath=None`) | **HIGH** (Scanner Metadata) | `setuptools 84.1+`, `urllib3 2.8+`, `msgpack 1.2.3+` (in upstream base SBOM) | Not installed inside `/opt/venv` (`setuptools==84.2.1` installed in builder; `urllib3` & `msgpack` unused). Flagged from upstream `python:3.13-slim` attestation SBOM. | `pip-audit --skip-editable` reports **`0` vulnerabilities** in active Python environment; `PyJWT 2.15.1` active. | `p22_final_api.json` shows `PkgPath=None` for these 3; `pip-audit --skip-editable` passed (`0` findings). | Negligible at runtime; creates Trivy HIGH noise until upstream `python:3.13-slim` attestation updates. | **PENDING** — Propose acceptance as verified upstream base-SBOM metadata. |
| `CVE-2025-68121` (1 **CRITICAL**) + 30 Go `stdlib` **HIGH** CVEs | `postgres:16-alpine` (`/usr/local/bin/gosu`, compiled with Go `v1.24.6`) | **CRITICAL / HIGH** | Go `1.24.13+` / `1.26.x` upstream rebuild of `postgres:16-alpine` | `gosu` runs once at PID 1 init to step down to `postgres` user; does not execute TLS handshakes or listen on network sockets (`CVE-2025-68121` involves `crypto/tls` resumption); `db` has zero public host ports. | Private `racemind_internal` Docker bridge only (`5432` never published in `docker-compose.production.yml`); **eliminated entirely if Managed PostgreSQL 16 (`APR-08`) is approved**. | `p23_postgres.json` + `docker-compose.production.yml` (`no ports on db`); Postgres `16.16` Alpine OS itself has 0 CRIT/0 HIGH. | Low while `db` remains isolated on internal network; mitigated permanently by Managed PostgreSQL 16 or upstream image update. | **PENDING** — Recommend Managed PostgreSQL (`APR-08`), or explicit owner exception acceptance if self-hosting `postgres:16-alpine`. |

- **Python Runtime Dependencies (`pip-audit --skip-editable`):** **0 CVEs** (`No known vulnerabilities found`).
- **Frontend Image (`docker-web`) & JS (`npm audit`):** **0 CVEs** across all severities (`alpine 3.23.5`, `nginx 1.31.2`, `USER 101`).
