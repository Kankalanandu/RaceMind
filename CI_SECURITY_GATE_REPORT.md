# RaceMind — CI Security Gate Report (`Phase 22`)

**Date:** 2026-12-17  
**Workflow File:** [`.github/workflows/ci.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.github/workflows/ci.yml)  
**Remote Execution Status:** **BLOCKED — REMOTE CI NOT EXECUTED** (no Git remote configured; local parity checks executed and passing)

---

## 1. Automated Security Gates Configured in `ci.yml`

| Gate | Trigger / Job | Failure Behavior |
|---|---|---|
| **Python Dependency Vulnerability Audit (`pip-audit`)** | `backend` (`pip-audit --desc --skip-editable`) | **FAILS CI** on any known PyPI vulnerability (`0` currently in `apps/api`). |
| **Backend Static Analysis & Tests (SQLite + PostgreSQL 16)** | `backend` (`ruff check src tests`, `alembic upgrade/check`, `pytest` SQLite + `TEST_DATABASE_URL` PostgreSQL) | **FAILS CI** on lint errors, migration drift, or any test failure (`112/112` local parity passed). |
| **Frontend Dependency Vulnerability Audit (`npm audit`)** | `frontend` (`npm audit --audit-level=high`) | **FAILS CI** on `HIGH`/`CRITICAL` npm advisories (`0` currently). |
| **Frontend Static Checks & Build** | `frontend` (`npm run lint`, `npm run build`) | **FAILS CI** on Oxlint errors, TypeScript errors, or Vite build failures. |
| **Compose Config & Image Builds** | `docker` (`docker compose config --quiet` for staging & production; `docker build` API & Web) | **FAILS CI** on invalid Compose config or build failures. |
| **Container Image CRITICAL Gate (Trivy)** | `docker` (`aquasecurity/trivy-action@0.35.0`, `exit-code: '1'`, `severity: CRITICAL`) on `racemind-api:ci` and `racemind-web:ci` | **FAILS CI** if any `CRITICAL` CVE appears in built `api` or `web` images (both verified at **`0 CRITICAL`** locally). |
| **Repository Secret Pattern Check** | `docker` (`grep` across `apps/`, `packages/`, `infrastructure/`) | **FAILS CI** if hardcoded secret literals match outside templates/tests (`0` matches locally). |

---

## 2. Severity Governance & Exception Policy

- **`CRITICAL`:** Blocks merge/release unconditionally unless an explicit documented exception is approved in writing. No broad `.trivyignore` wildcard files are permitted.
- **`HIGH`:** Evaluated per package/CVE reachability and fixed-version availability; all `HIGH` findings with upstream fixes (`python-jose`/`ecdsa`, Alpine `nginx`/`brotli`/`libcrypto3`/etc.) were remediated in Phase 22. Upstream-unfixed `debian:13.8` OS packages and upstream `postgres:16-alpine` `gosu` findings are tracked below.
- **`MEDIUM` / `LOW`:** Recorded and reviewed in [`SECURITY_FINDINGS_REGISTER.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/SECURITY_FINDINGS_REGISTER.md).

### Formally Documented Exceptions

| CVE(s) | Package | Image | Justification & Reachability Evidence | Owner | Review Date | Expiry / Reassessment Condition |
|---|---|---|---|---|---|---|
| `CVE-2025-68121` (+ 30 HIGH in Go stdlib) | `stdlib v1.24.6` inside `/usr/local/bin/gosu` | `postgres:16-alpine` | `gosu` is only invoked locally at PID 1 init to drop root privileges; performs no TLS or network I/O (`CVE-2025-68121` targets `crypto/tls` session resumption); `db` has zero host port exposure. | Release Manager / DBA | `2026-12-17` | Next `postgres:16-alpine` upstream rebuild with Go `>= 1.24.13`, or cutover to Managed PostgreSQL 16 (removes `db` container). |
| `57 HIGH` Debian `13.8` OS CVEs (`util-linux`, `curl`, `libsqlite3`, `krb5`, `ncurses`, `systemd`, `dpkg`, `libacl1`, `perl-base`) | System OS packages (`FixedVersion: none`) | `racemind-api` (`python:3.13-slim`) | Verified `FixedVersion = ""` in Debian `trixie` security tracker (`Trivy DB v2`). Unprivileged `USER racemind`; SQLite, Kerberos, interactive login/mount CLI unused at runtime. | AppSec / DevOps | `2026-12-17` | Re-run Trivy weekly and rebuild whenever Debian `13` (`python:3.13-slim`) publishes upstream patches. |
| `5 HIGH` SBOM Metadata (`CVE-2025-47273`, `CVE-2026-97687`, `97689`, `114613`, `GHSA-6v7p-g79w-8964`) | `setuptools 70.3.0`, `urllib3 2.7.0`, `msgpack 1.1.2` (`PkgPath=None`) | `racemind-api` (`python:3.13-slim` attestation SBOM) | Packages are absent from `/opt/venv` (`setuptools==84.2.1` installed; `urllib3`/`msgpack` unused; `pip-audit` shows `0` vulnerabilities). Artifact comes from upstream `python:3.13-slim` base image metadata. | AppSec | `2026-12-17` | Upstream `python:3.13-slim` image rebuild. |
