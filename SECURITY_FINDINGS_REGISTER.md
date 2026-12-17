# RaceMind — Security Findings Register (`Phase 22 -> Phase 23 Verified`)

**Date:** 2026-12-17  
**Branch:** `security/v1.0.0-remediation` (`2c7f40e`; fast-forward ready onto `release/v1.0.0-prep` @ `a6c68ef`)  
**Scanner & Tooling (Phase 23 Re-Verified):** Trivy `v0.77.0` (Vuln DB `v2`), `pip-audit 2.10.1 --skip-editable`, `npm audit`, repository secret scan  
**Artifact Inventory:** Machine-readable JSON, human-readable CRITICAL/HIGH tables, and CycloneDX `1.x` SBOMs (`216` API components, `71` Web components, `51` Postgres components) audited locally.

---

## 1. Baseline vs. Final Security Posture Comparison (Re-Verified in Phase 23)

| Surface / Artifact | Phase 21 Baseline (`a6c68ef`) | Phase 22 Final (After Remediation) | Net Delta |
|---|---|---|---|
| **Frontend / Nginx Image (`racemind-web`)** | `126` (`5 CRITICAL`, `31 HIGH`, `33 MEDIUM`, `57 LOW`) on `nginxinc/nginx-unprivileged:stable-alpine` (`alpine 3.24.2`, `91 MB`) | **`0` (`0 CRITICAL`, `0 HIGH`, `0 MEDIUM`, `0 LOW`)** on `nginxinc/nginx-unprivileged:alpine3.23` (`alpine 3.23.5`, `nginx 1.31.2`, `apk upgrade --no-cache`, `107 MB`, `USER 101`) | **`-126` (`-5 CRIT`, `-31 HIGH`)** |
| **Backend API Image (`racemind-api`)** | `380` (`1 CRITICAL`, `63 HIGH`, `125 MEDIUM`, `166 LOW`, `25 UNKNOWN`) (`787 MB`, `debian 13.8`) | **`378` (`0 CRITICAL`, `62 HIGH`, `125 MEDIUM`, `166 LOW`, `25 UNKNOWN`)** (`761 MB`, `debian 13.8`, `USER racemind`) | **`-1 CRITICAL`, `-1 HIGH`** (`0` runtime Python vulns) |
| **Python Runtime Venv (`pip-audit`)** | `3` findings across `python-jose 3.5.0` and `ecdsa 0.19.2` | **`0` findings (`No known vulnerabilities found`)** via `PyJWT 2.15.1` migration | **`-3` (`100%` clean)** |
| **JavaScript Bundle (`npm audit`)** | `0` vulnerabilities | **`0` vulnerabilities** (`158` lockfile packages) | `0` |
| **PostgreSQL Image (`postgres:16-alpine`)** | `69` (`1 CRITICAL`, `30 HIGH`, `34 MEDIUM`, `4 LOW`) (`435 MB`, `alpine 3.25.1`) | **`69` (`1 CRITICAL`, `30 HIGH`, `34 MEDIUM`, `4 LOW`)** (`66` in upstream `/usr/local/bin/gosu` Go stdlib `v1.24.6`; `0` in PostgreSQL engine) | Unchanged upstream (`NOT EXPLOITABLE WITH EVIDENCE`) |

---

## 2. Detailed CRITICAL & HIGH Findings Register

### 2.1 Python Ecosystem Findings (`python-pkg`)

| CVE / ID | Package & Version | Fixed Version | Layer / Origin | Severity | Description & Reachability in RaceMind | Classification | Disposition |
|---|---|---|---|---|---|---|---|
| `CVE-2026-85394` (`PYSEC-2026-4298`) | `python-jose==3.5.0` | None upstream | API `/opt/venv` | **CRITICAL** | Improper asymmetric public key validation in HMAC setup (DER public key confusion if untrusted algorithms/keys allowed). RaceMind strictly enforced `HS256`, but library is unmaintained. **Migrated entirely to `PyJWT 2.15.1`**. | **REMEDIATED** | Replaced `python-jose` in `pyproject.toml`, `security.py`, `deps.py`, `ws_endpoint.py` and uninstalled package. |
| `CVE-2024-23342` (`PYSEC-2026-1325`) | `ecdsa==0.19.2` | None upstream | API `/opt/venv` (transitive from `python-jose`) | **HIGH** | Minerva timing side-channel in P-256 ECDSA signing. Unreachable in `HS256` symmetric auth and **completely removed** upon uninstalling `python-jose`/`ecdsa`/`rsa`. | **REMEDIATED** | Uninstalled alongside `python-jose`. |
| `CVE-2025-47273` (`+ 2 MED/LOW`) | `setuptools==70.3.0` | `78.1.1` / `84.1.0` | Base image `python:3.13-slim` third-party SBOM metadata (`PkgPath=None`) | **HIGH** (Scanner Metadata) | Path traversal in `PackageIndex.download()`. Builder explicitly upgrades `/opt/venv` to `setuptools==84.2.1` and `pip-audit` shows zero `setuptools` vulns in runtime env; flagged entry originates solely from `python:3.13-slim` upstream image SBOM metadata. | **NOT EXPLOITABLE WITH EVIDENCE** | Not reachable in API runtime (`PackageIndex` unused and `84.2.1` installed). |
| `CVE-2026-97687`, `CVE-2026-97689` (`+ 1 MED`) | `urllib3==2.7.0` | `2.8.0` | Base image `python:3.13-slim` SBOM metadata (`PkgPath=None`) | **HIGH** (Scanner Metadata) | Upstream `python:3.13-slim` SBOM metadata; RaceMind HTTP egress uses `httpx`, not `urllib3`, and `urllib3` is absent from `/opt/venv` runtime packages (`pip-audit`). | **NOT EXPLOITABLE WITH EVIDENCE** | Upstream base image SBOM artifact; unreachable at runtime. |
| `CVE-2026-114613`, `GHSA-6v7p-g79w-8964` | `msgpack==1.1.2` | `1.2.3` | Base image `python:3.13-slim` SBOM metadata (`PkgPath=None`) | **HIGH** (Scanner Metadata) | Upstream `python:3.13-slim` SBOM metadata; `msgpack` is neither declared in `pyproject.toml` nor present in `/opt/venv`. | **NOT EXPLOITABLE WITH EVIDENCE** | Upstream base image SBOM artifact; unreachable at runtime. |

---

### 2.2 Frontend / Nginx Alpine Ecosystem Findings (`alpine`)

All **5 CRITICAL** and **31 HIGH** findings detected in Phase 21 (`nginxinc/nginx-unprivileged:stable-alpine`, `alpine 3.24.2`) had upstream Alpine `3.23` patches available and were **100% eliminated** by switching [apps/web/Dockerfile](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/Dockerfile) to `nginxinc/nginx-unprivileged:alpine3.23` with `apk upgrade --no-cache` (`USER 101`, `nginx 1.31.2`, `alpine 3.23.5`):

| Package (Phase 21 -> Final) | CVEs Fixed | Severity | Origin & Exploitability Before Fix | Classification |
|---|---|---|---|---|
| `brotli-libs` (`1.2.0-r1` -> `1.2.1-r0`) | `CVE-2026-111497` | **CRITICAL** | Out-of-bounds write in Google Brotli decoder. Fixed via Alpine package upgrade. | **REMEDIATED** |
| `nginx` (`1.30.6-r1` -> `1.31.2`) | `CVE-2026-113425`, `121810`, `123007`, `123633` (**CRIT**); `CVE-2026-118899`, `123634` (**HIGH**) | **CRITICAL / HIGH** | Worker use-after-free / HTTP/2/3 / mail proxy worker bugs (note HTTP/3 & mail proxy disabled in `nginx.conf`, HTTP/2 TLS handled at external LB, but upgraded cleanly to `nginx 1.31.2`). | **REMEDIATED** |
| `busybox`, `busybox-binsh`, `ssl_client` (`1.37.0-r31` -> `1.37.0-r33`) | `CVE-2026-140044`, `38754` | **HIGH** | Unconfigured httpd disclosure / shell heap overflow. | **REMEDIATED** |
| `libcrypto3`, `libssl3` (`3.5.9-r0` -> `3.5.10-r0`) | `CVE-2026-107494`, `124709` | **HIGH** | OpenSSL 3.5 vulnerabilities. | **REMEDIATED** |
| `curl`, `libcurl` (`8.22.0-r0` -> `8.23.0-r0`), `libexpat` (`2.9.0-r0` -> `2.11.0-r0`), `libxml2`, `libxslt`, `musl`, `musl-utils`, `zlib` | `CVE-2026-92392`, `113351`, `115506`, `117610`, `118370`, `86138..86144`, `11979`, `125350`, `87636`, `9947`, `107891`, `85091` | **HIGH** | All 31 Alpine HIGH CVEs patched to `FixedVersion` in `alpine 3.23` (`Trivy Web Final: 0 total vulns`). | **REMEDIATED** |

---

### 2.3 Backend API Debian `13.8` OS Findings (`debian`)

After `apt-get upgrade -y`, `0 CRITICAL` and `57 HIGH` Debian `13.8` (`trixie`) findings remain across `14` OS packages in `python:3.13-slim`. Every single one reports **`FixedVersion = ""` (no Debian `trixie` patch released upstream)**:

| Package Group (`debian:13.8`) | Installed Version | Fixed Version | HIGH CVE Count & IDs | Reachability / Exposure Assessment | Classification |
|---|---|---|---|---|---|
| `util-linux` suite (`bsdutils`, `libblkid1`, `liblastlog2-2`, `libmount1`, `libsmartcols1`, `libuuid1`, `login`, `mount`, `util-linux`) | `2.41.5-0+deb13u1` | None | `4` CVEs x 9 pkgs = `36` (`CVE-2026-76642`, `78408`, `78409`, `78410`) | Local mount/login CLI & partition utilities running unprivileged as `USER racemind` (`uid=999`, `sbin/nologin`); never invoked by FastAPI HTTP routes. | **UNFIXED UPSTREAM** |
| `curl`, `libcurl4t64` | `8.14.1-2+deb13u7` | None | `2` x 2 pkgs = `4` (`CVE-2026-12064`, `8458`) | Used only by local container `HEALTHCHECK` against `http://127.0.0.1:8000/api/v1/ready` (`httpx` handles OpenF1 egress, not `curl`). | **UNFIXED UPSTREAM** |
| `libsqlite3-0` | `3.46.1-7+deb13u2` | None | `4` (`CVE-2026-119373`, `119374`, `119379`, `119586`) | Production API uses PostgreSQL `16` via `psycopg2`; `libsqlite3` only handles untrusted SQL if directly loaded (SQLite disabled in prod/staging). | **UNFIXED UPSTREAM** |
| `krb5` (`libgssapi-krb5-2`, `libk5crypto3`, `libkrb5-3`, `libkrb5support0`) | `1.21.3-5+deb13u2` | None | `1` x 4 pkgs = `4` (`CVE-2026-137717`) | Kerberos auth is unused (PostgreSQL uses `scram-sha-256`, HTTP uses `HS256` JWT). | **UNFIXED UPSTREAM** |
| `ncurses` (`libncursesw6`, `libtinfo6`, `ncurses-base`, `ncurses-bin`) | `6.5+20250216-2` | None | `1` x 4 pkgs = `4` (`CVE-2025-69720`) | Terminal UI library; no interactive TTY exposure in API daemon. | **UNFIXED UPSTREAM** |
| `systemd` libs (`libsystemd0`, `libudev1`) | `257.13-1~deb13u1` | None | `1` x 2 pkgs = `2` (`CVE-2026-16742`) | Non-systemd container runtime (`exec uvicorn`). | **UNFIXED UPSTREAM** |
| `dpkg` (`1.22.22`), `libacl1` (`2.3.2-2+b1`), `perl-base` (`5.40.1-6+deb13u1`) | Same | None | `3` (`CVE-2026-91094`, `54369`, `9538`) | Local package manager/POSIX ACL/base Perl not invoked by runtime API. | **UNFIXED UPSTREAM** |

---

### 2.4 PostgreSQL Image Findings (`postgres:16-alpine`)

| Package | Installed Version | Fixed Version | Severity & CVEs | Reachability & Controls | Classification |
|---|---|---|---|---|---|
| `stdlib` (`/usr/local/bin/gosu`) | `v1.24.6` | Go `1.24.13+` / `1.26.x` | **1 CRITICAL** (`CVE-2025-68121`: `crypto/tls` session resumption) + **30 HIGH** (`CVE-2025-61726..CVE-2026-111943`) | Upstream binary bundled in official Docker `postgres:16-alpine`. Only runs once at container init to exec `su-exec`/drop privileges to `postgres`; `gosu` performs zero TLS handshakes or network I/O, and `db` has zero public host port exposure (`racemind_internal` only). | **NOT APPLICABLE WITH EVIDENCE** / **REQUIRES OWNER ACCEPTANCE** (if self-hosting) |

> **Managed PostgreSQL Note (Phase 23 Review):** Adopting **Managed PostgreSQL 16** (recommended in [`PHASE_23_DEPLOYMENT_HANDOFF.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/PHASE_23_DEPLOYMENT_HANDOFF.md)) removes the `postgres:16-alpine` container (`gosu`) from production completely. However, managed PostgreSQL does **not** automatically solve all database security risks: operators must still enforce VPC-private ingress allowlisting, TLS (`sslmode=require`), least-privilege database roles, strong rotated credentials, encryption at rest, and verified restore testing (`pg_restore`).

---

## 3. Phase 23 Re-Scan Summary (`2026-12-17`)

- **Trivy `v0.77.0`:** `docker-api:latest`: `378` (`0 CRITICAL`, `62 HIGH`, `125 MEDIUM`, `166 LOW`, `25 UNKNOWN` — `57` upstream-unfixed Debian `13.8` + `5` `python:3.13-slim` base SBOM metadata `PkgPath=None`, zero runtime Python CVEs); `docker-web:latest`: **`0`**; `postgres:16-alpine`: `69` (`1 CRITICAL`, `30 HIGH`, `34 MEDIUM`, `4 LOW`). All remaining `api` and `postgres` findings require formal owner exception acceptance in [`OWNER_RELEASE_APPROVAL_REGISTER.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/OWNER_RELEASE_APPROVAL_REGISTER.md).
- **`pip-audit --skip-editable`:** `No known vulnerabilities found` (`0`).
- **`npm audit`:** `found 0 vulnerabilities` (`0`).
- **Secret Scan:** `0` hardcoded secrets across `apps/`, `packages/`, `infrastructure/`, `.github/`.


---

## 4. Phase 24A Owner Security Exception Acceptance (`2026-12-17`)

- **Owner Approval Status:** **APPROVED (`APR-01`)** on `2026-12-17` via explicit Phase 24 / Phase 24A (Revised Authorization), recorded in [`OWNER_RELEASE_APPROVAL_REGISTER.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/OWNER_RELEASE_APPROVAL_REGISTER.md).
- **Accepted Residual Risk Scope (Findings Remain Technically Present):**
  1. **Backend API (`racemind-api`):** `57` unfixed Debian `13.8` OS `HIGH` findings (`FixedVersion: none`) and `5` upstream `python:3.13-slim` base SBOM metadata `HIGH` findings (`PkgPath=None`). (`0` `CRITICAL` findings; `pip-audit --skip-editable` reports `0` Python runtime CVEs.)
  2. **PostgreSQL (`postgres:16-alpine`):** `CVE-2025-68121` (`CRITICAL`) and `30` `HIGH` findings in upstream `/usr/local/bin/gosu` (`Go v1.24.6`).
- **Disposition Note:** Technical findings and severities above are preserved unaltered without suppression, deletion, or reclassification. They remain active until resolved by upstream Debian/Go image updates or eliminated from the production stack by selecting Managed PostgreSQL (`APR-08`).
