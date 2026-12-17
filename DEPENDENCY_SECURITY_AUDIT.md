# RaceMind — Dependency Security Audit (`v1.0.0-rc1`)

**Date:** 2026-12-17  
**Baseline Release Candidate:** `v1.0.0-rc1` (`cf5974e` + Phase 19 changes)  
**Audit Tools Used:**
- Python: `pip-audit 2.10.1` against `apps/api/venv`
- Frontend: `npm audit` against `apps/web/package-lock.json`
- Docker Base Images: Static inspection of `apps/api/Dockerfile`, `apps/web/Dockerfile`, and `infrastructure/docker/docker-compose.yml` (`trivy` / `grype` / `docker-scout` not installed)

---

## Executive Summary

| Scope | Status | Initial Findings | Post-Remediation Findings | Residual Risk |
|---|---|---|---|---|
| **Backend Python (`apps/api`)** | **VERIFIED** | 25 findings across 7 packages | **3 findings across 2 packages** (`python-jose`, `ecdsa`) — 0 upstream fixes available; non-exploitable under `HS256` symmetric config | **LOW** (Accepted; post-v1.0.0 migration to `PyJWT >= 2.15.0` recommended) |
| **Frontend (`apps/web`)** | **VERIFIED** | 0 vulnerabilities | **0 vulnerabilities** (`npm audit`: `found 0 vulnerabilities`) | **NONE** |
| **Docker Base Image Pinning** | **VERIFIED** | Minor/major floating tags (`:3.13-slim`, `:24-alpine`, `:1.27-alpine`, `:16-alpine`) | Documented (recommended `@sha256:` digest pinning for stricter supply-chain immutability) | **INFORMATIONAL / LOW** |
| **Docker Image CVE Scanning** | **NOT VERIFIED** | No local container scanner (`trivy`, `grype`, `docker-scout` absent) | Same | Unknown OS-level image CVEs in base Alpine/Debian layers |

---

## 1. Backend Python Audit (`pip-audit`)

### 1.1 Initial Scan (`apps/api/venv`)

Initial execution of `pip-audit` reported **25 known vulnerability records across 7 packages** (`certifi==2026.7.22`, `dnspython==2.8.0`, `ecdsa==0.19.2`, `pip==25.2`, `pyasn1==0.6.4`, `pyjwt==2.14.0`, `python-jose==3.5.0`). Workspace editable packages (`racemind-api`, `racemind-config`, `racemind-schemas` version `0.1.0`) were skipped because they are local packages not published to PyPI.

### 1.2 Remediation Applied

Compatible upgrades and hygiene cleanup were executed in `apps/api/venv`:

```powershell
python -m pip install --upgrade "pip>=26.2" "certifi>=2026.10.18" "dnspython>=2.9.2" "pyasn1>=0.6.5"
pip uninstall -y pyjwt
```

Resolved versions:
- `pip`: `25.2` -> `26.3.1`
- `certifi`: `2026.7.22` -> `2026.11.20`
- `dnspython`: `2.8.0` -> `2.9.2`
- `pyasn1`: `0.6.4` -> `0.6.5`
- `PyJWT`: `2.14.0` -> **Removed** (orphan leftover not declared in `apps/api/pyproject.toml` and never imported anywhere in `apps/api/src/` or `packages/`)

### 1.3 Post-Remediation Classification & Risk Assessment

Re-running `pip-audit` after upgrades yielded **3 known vulnerability entries across 2 packages**, with **0 findings** remaining in `pip`, `certifi`, `dnspython`, `pyasn1`, or `PyJWT`.

| Package & Version | Dependency Type | Advisory ID / Aliases | Fix Available | Severity | Impact on RaceMind & Disposition |
|---|---|---|---|---|---|
| `certifi==2026.7.22` -> `2026.11.20` | Transitive (`httpx`, `httpcore`, `requests`) | `PYSEC-2026-4320` (`GHSA-6q48-6c7w-9gw2`) | `2026.10.18` | **MEDIUM** | Revoked `emSign ECC Root CA - G3` root certificate. **FIXED** by upgrading to `2026.11.20`. |
| `dnspython==2.8.0` -> `2.9.2` | Transitive (`email-validator` -> `racemind-schemas`) | `CVE-2026-114605` (`GHSA-45c3-73f7-pv4m`), `CVE-2026-128089` (`GHSA-vvf4-9x63-8xvv`) | `2.9.0`, `2.9.2` | **MEDIUM** | DNS wire decompression / `WKS` parser CPU/memory DoS. RaceMind does not parse untrusted raw zone files. **FIXED** by upgrading to `2.9.2`. |
| `pyasn1==0.6.4` -> `0.6.5` | Transitive (`python-jose` -> `rsa`) | `CVE-2026-119194`, `CVE-2026-119195`, `CVE-2026-119196`, `CVE-2026-119197` | `0.6.5` | **MEDIUM** | Quadratic CPU growth decoding untrusted ASN.1 `BIT STRING` / `OCTET STRING` / `REAL` / long tags. **FIXED** by upgrading to `0.6.5`. |
| `pip==25.2` -> `26.3.1` | Build/tooling CLI only (not runtime) | `PYSEC-2026-1795`, `1796`, `2875`, `2876`, `196`, `3721` | `25.3` .. `26.2` | **LOW** | Malicious sdist/wheel extraction traversal during package install. Never invoked at API runtime. **FIXED** by upgrading to `26.3.1`. |
| `pyjwt==2.14.0` -> *Uninstalled* | Orphan environment package (`Required-by: none`) | `PYSEC-2026-4141`, `PYSEC-2026-4183` | `2.15.0` | **LOW** (Dead code) | RaceMind uses `python-jose`, not `PyJWT`. **REMOVED** from `apps/api/venv` to eliminate ambiguity and unused attack surface. |
| `python-jose==3.5.0` | Direct (`apps/api/pyproject.toml`) | `PYSEC-2026-4298` (`CVE-2026-85394`, `GHSA-3qf3-8w2g-rqmx`) | **None upstream** | **MEDIUM** (Theoretical) / **LOW** (Actual) | Asymmetric public key confusion when passing raw DER public keys into HMAC verification without explicit algorithm restrictions. RaceMind uses symmetric `HS256` (`settings.ALGORITHM = "HS256"`), enforces >=32-byte `SECRET_KEY` in staging/prod, and explicitly passes `algorithms=[settings.ALGORITHM]` in both HTTP (`apps/api/src/api/deps.py`) and WebSocket (`apps/api/src/live/ws_endpoint.py`) decode paths. **ACCEPTED RESIDUAL RISK** for `v1.0.0`. |
| `ecdsa==0.19.2` | Transitive (`python-jose`) | `PYSEC-2026-1325` (`CVE-2024-23342`, `GHSA-wj6h-64fc-37mp`) | **None upstream** | **LOW** | Minerva timing side-channel in `ecdsa.SigningKey.sign_digest()` on P-256. RaceMind signs/verifies exclusively with HMAC-SHA256 (`HS256`) and never invokes ECDSA key generation or signing. **ACCEPTED RESIDUAL RISK** for `v1.0.0`. |

> **Recommendation (Post-`v1.0.0`):** Replace `python-jose` with `PyJWT[crypto] >= 2.15.0` (which removes both `python-jose` and its unmaintained transitive `ecdsa` dependency) as a planned post-release security cleanup. Not performed in Phase 20 to avoid altering the validated auth stack unnecessarily when `HS256` usage is unaffected.

---

## 2. Frontend JavaScript / TypeScript Audit (`npm audit`)

Verified against `apps/web/package-lock.json` (`lockfileVersion: 3`, `158` total lockfile package entries):

```text
> npm audit
found 0 vulnerabilities
```

- **Production dependencies:** Clean (`0` critical, `0` high, `0` moderate, `0` low).
- **Development dependencies:** Clean (`0` vulnerabilities; includes `@playwright/test` added for E2E staging validation).
- **Previous fixes / regressions:** None required; `npm run lint`, `tsc -b`, and `vite build` are verified in Task G after all changes.

---

## 3. Docker Base Image Audit

Static inspection of container manifests (`apps/api/Dockerfile`, `apps/web/Dockerfile`, `infrastructure/docker/docker-compose.yml`):

| Image Reference | Role | Non-Root Execution | Pinning Status | Risk Classification |
|---|---|---|---|---|
| `python:3.13-slim` | API builder & runtime (`apps/api/Dockerfile`) | `USER racemind` (`uid=999`) in runtime stage | Minor version tag (`3.13-slim`), not SHA256 digest | **INFORMATIONAL** |
| `node:24-alpine` | Frontend builder only (`apps/web/Dockerfile`) | Build-time only (not shipped in runtime image) | Major version tag (`24-alpine`), not SHA256 digest | **INFORMATIONAL** |
| `nginxinc/nginx-unprivileged:1.27-alpine` | Frontend runtime (`apps/web/Dockerfile`) | Unprivileged `nginx` (`uid=101`), port `8080` | Minor version tag (`1.27-alpine`), not SHA256 digest | **INFORMATIONAL** |
| `postgres:16-alpine` | Database (`docker-compose.yml`) | Official Postgres entrypoint / container user; internal network only (no host ports exposed) | Major version tag (`16-alpine`), not SHA256 digest | **INFORMATIONAL** |

**Container Image Vulnerability Scanner Status:** **NOT VERIFIED** — neither `trivy`, `grype`, nor `docker scout` is installed in the current Windows environment. Image-layer OS vulnerability scanning should be added to an external container registry or CI security gate when remote CI is enabled.
