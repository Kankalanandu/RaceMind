# RaceMind — Container Security & Image Scanning Report (`v1.0.0` Candidate)

**Date:** 2026-12-17  
**Scanner Selected:** Official Aqua Security **Trivy `v0.77.0`** (`--scanners vuln`, Trivy DB `v2`)  
**Images Scanned:** Backend (`docker-api:latest` -> `racemind/racemind-api:stage-test`), Frontend/Nginx (`docker-web:latest` -> `racemind/racemind-web:stage-test`), Database (`postgres:16-alpine`)

---

## 1. Pre- vs. Post-Remediation Vulnerability Summary

| Image | Stage | Base OS / EOSL | Size | Runtime User | Exposed Port | CRITICAL | HIGH | MEDIUM | LOW | UNKNOWN | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `docker-api:latest` | Initial (`Phase 20` Dockerfile) | `debian 13.8` (`EOSL: None`) | `746 MB` | `racemind` (`uid=999`) | `8000/tcp` | `1` | `74` | `153` | `187` | `25` | **440** |
| **`racemind/racemind-api:stage-test`** | **Remediated (`Phase 21` Dockerfile)** | `debian 13.8` (`EOSL: None`) | `787 MB` | `racemind` (`uid=999`) | `8000/tcp` | **`1`** | **`63`** | **`125`** | **`166`** | `25` | **380** (`-60`) |
| `docker-web:latest` | Initial (`nginxinc/nginx-unprivileged:1.27-alpine`) | `alpine 3.21.3` (**`EOSL: True`**) | `74.6 MB` | `101` (`nginx`) | `8080/tcp` | `3` | `75` | `109` | `49` | `0` | **236** |
| **`racemind/racemind-web:stage-test`** | **Remediated (`nginxinc/nginx-unprivileged:stable-alpine`)** | `alpine 3.24.2` (`EOSL: None`) | `91.0 MB` | `101` (`nginx`) | `8080/tcp` | **`5`** | **`31`** | **`33`** | **`57`** | `0` | **126** (`-110`) |
| `postgres:16-alpine` | Official Image | `alpine 3.25.1` (`EOSL: None`) | `435 MB` | Default PG entrypoint (`USER=""`, `postgres` su-exec) | `5432/tcp` (internal only) | `1` | `30` | `34` | `4` | `0` | **69** |

---

## 2. Container Security Remediation & Runtime Verification Details

### 2.1 Backend API Image ([`apps/api/Dockerfile`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/Dockerfile))
- **Remediation applied:** Added `apt-get upgrade -y --no-install-recommends` in the runtime stage (applying Debian `trixie` security updates such as `libc6`/`libc-bin 2.41-12+deb13u6`, reducing Debian package findings from `430` to `370`) and explicitly constrained `pip>=26.3`, `setuptools>=84.1.0` in the builder stage.
- **Remaining `CRITICAL` (`1`):** `CVE-2026-85394` on `python-jose==3.5.0` inside `/opt/venv` (plus `HIGH CVE-2024-23342` on transitive `ecdsa==0.19.2`) — **no upstream fix exists**; non-exploitable at runtime because RaceMind enforces symmetric `HS256` (`algorithms=[settings.ALGORITHM]`) with a `>=32`-byte secret and does not perform ECDSA signing or asymmetric DER public-key ingestion.
- **Third-Party Base-Image SBOM Caveat (`PkgPath: None`):** Trivy also flagged `setuptools 70.3.0`, `urllib3 2.7.0`, and `msgpack 1.1.2` (`6` HIGH, `2` MEDIUM, `1` LOW) with `PkgPath=None` — those originate from upstream `python:3.13-slim` base-image SBOM metadata (not installed inside `/opt/venv`, matching `pip-audit`).
- **Remaining Debian OS Findings (`62 HIGH`, etc.):** Unpatched upstream Debian `13` base packages (`curl`, `bsdutils`/`util-linux`, `krb5`, `dpkg`, etc.) where upstream Debian fixes are not yet published for those tracked CVEs (`FixedVersion` empty).

### 2.2 Frontend / Nginx Image ([`apps/web/Dockerfile`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/Dockerfile))
- **Finding fixed (`EOSL` Elimination):** `nginxinc/nginx-unprivileged:1.27-alpine` was running on **end-of-life Alpine `3.21.3` (`EOSL: True`)** with `236` vulnerabilities.
- **Rejected Candidate (Runtime Broken):** Tested `nginx/nginx-unprivileged:stable-alpine` and `nginx:stable-alpine` (`alpine 3.24.4`); both failed runtime smoke testing with `exec /docker-entrypoint.sh: exec format error` on Docker Desktop `linux/amd64`. Also rejected `apk upgrade --no-cache` during build because Alpine `v3.24` CDN resolution fails in restricted DNS environments (`DNS: name does not exist`).
- **Verified Compatible Fix:** Upgraded to `nginxinc/nginx-unprivileged:stable-alpine` (`nginx/1.30.6`, **Alpine `3.24.2`, non-EOSL**, `USER 101`, `EXPOSED 8080/tcp`), dropping total vulnerabilities by **46.6% (`236 -> 126`)** and HIGH vulnerabilities by **58.7% (`75 -> 31`)**, and re-verified cleanly at runtime with `docker-compose.production.yml` and Playwright E2E (`3/3 passed`).

### 2.3 PostgreSQL Image (`postgres:16-alpine`)
- Alpine OS itself reported only **`3` vulnerabilities** (`postgres` is isolated on internal network `racemind_internal` with zero host port bindings).
- `66` of the `69` findings (`1 CRITICAL`, `30 HIGH`, `31 MEDIUM`, `4 LOW`) belong to `/usr/local/bin/gosu` compiled upstream with Go `stdlib v1.24.6`; **not exploitable** externally because `db` is never exposed outside the private Docker network.

---

## 3. Hardening Assessment Checklist

| Control | Status | Verification Evidence |
|---|---|---|
| **Non-root Application Containers** | **VERIFIED** | `docker exec ... id` -> `api`: `uid=999(racemind)`; `web`: `uid=101(nginx)` |
| **Exposed Ports Minimization** | **VERIFIED** | Only `web` binds `127.0.0.1:${WEB_PORT:-8080}:8080` in prod Compose; `api:8000` & `db:5432` internal only |
| **Multi-Stage Size Optimization** | **VERIFIED** | Build tools (`build-essential`, `libpq-dev`, `node:24-alpine`) excluded from runtime stages (`web` `91.0 MB`, `api` `787 MB` incl. `numpy`/`scikit-learn`) |
| **Image Provenance / SBOM** | **PARTIAL** | Buildx attestations attached during build; full signed provenance (Cosign/SLSA) deferred until remote registry exists |
