# RaceMind — Backend Security Remediation Report (`Phase 22`)

**Date:** 2026-12-17  
**Components Updated:**
- [`apps/api/pyproject.toml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/pyproject.toml)
- [`apps/api/src/core/security.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/core/security.py)
- [`apps/api/src/api/deps.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/api/deps.py)
- [`apps/api/src/live/ws_endpoint.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/ws_endpoint.py)
- [`apps/api/tests/security/test_security.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/tests/security/test_security.py)

---

## 1. Independent Investigation of `python-jose==3.5.0` & `ecdsa==0.19.2`

### Findings Verified
- **`CVE-2026-85394` (`PYSEC-2026-4298`, CRITICAL in NVD/Trivy):** Incomplete key-confusion fix in `python-jose <= 3.5.0` allowing raw DER-encoded asymmetric public keys to initialize HMAC verification if untrusted algorithms are accepted.
- **`CVE-2024-23342` (`PYSEC-2026-1325`, HIGH):** Minerva timing attack in transitive pure-Python `ecdsa==0.19.2` on P-256 curve operations.
- **Reachability Evaluation Prior to Migration:** RaceMind's `create_access_token()`, `get_current_user()`, and `ws_endpoint.authenticate_token()` already forced `settings.ALGORITHM = "HS256"` with symmetric `SECRET_KEY` (>=32 bytes in staging/production) and explicit `algorithms=[settings.ALGORITHM]`, keeping the vulnerable code paths unreachable. However, `python-jose` has stalled upstream security maintenance and keeps both CVEs on every Trivy & `pip-audit` run.

---

## 2. Migration to `PyJWT 2.15.1` (`>=2.15.0,<3.0.0`)

Because `PyJWT >= 2.15.0` resolves historical `PyJWT` advisories (`PYSEC-2026-4141`, `PYSEC-2026-4183`), actively receives security updates, removes `python-jose`, `ecdsa`, and `rsa` completely, and supports symmetric `HS256` tokens natively:

1. **Dependencies Updated ([`pyproject.toml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/pyproject.toml)):**
   - Replaced `"python-jose[cryptography]>=3.3.0"` with `"PyJWT>=2.15.0,<3.0.0"`.
   - Added `"pip-audit>=2.10.0"` to `[project.optional-dependencies] dev`.
   - Uninstalled `python-jose 3.5.0`, `ecdsa 0.19.2`, and `rsa 4.9.1` from `apps/api/venv`.
2. **All JWT Code Paths Migrated & Hardened:**
   - `apps/api/src/core/security.py`: Switched to `import jwt` (`HS256`, UTC `exp` and `sub` claims preserved).
   - `apps/api/src/api/deps.py`: Replaced `JWTError` with `jwt.InvalidTokenError` and added `options={"require": ["exp", "sub"]}` alongside explicit `algorithms=[settings.ALGORITHM]`.
   - `apps/api/src/live/ws_endpoint.py`: Replaced `JWTError` with `jwt.InvalidTokenError` and enforced `options={"require": ["exp", "sub"]}` + `algorithms=[settings.ALGORITHM]`.
3. **JWT Security Regression Tests Added ([`test_security.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/tests/security/test_security.py)):**
   - `test_jwt_valid_token_and_superuser_rbac`: Valid `HS256` issuance/verification & `403`/`200` RBAC isolation.
   - `test_jwt_wrong_secret_and_tampered_signature_rejected`: Wrong signing key & modified payload/signature -> HTTP `401`.
   - `test_jwt_unsupported_algorithm_none_and_confusion_rejected`: Forged `alg=none`, `alg=RS256`, and `alg=HS512` headers -> HTTP `401`.
   - `test_jwt_missing_required_claims_rejected`: Missing `exp` or `sub` claims -> HTTP `401`.
   - WebSocket valid/expired/invalid token checks verified via `tests/live/test_websocket.py` and Docker `WS /ws/live` (`101`, ping/pong).

---

## 3. Backend Base Image & Dependency Verification

- **Base Image:** `python:3.13-slim` (`debian:13.8` non-EOSL); runtime stage executes `apt-get upgrade -y`, installs only `libpq5` + `curl` (no compilers/headers shipped from builder), runs as `USER racemind` (`uid=999`), size dropped from `787 MB` -> **`761 MB`**.
- **Runtime Verification After Remediation:**
  - `pip-audit`: **`No known vulnerabilities found`** (`0` advisories).
  - `ruff check src tests`: **`All checks passed!`** (`0` errors).
  - `pytest tests/ --tb=short -q` (SQLite): **`112 passed in 13.52s`**.
  - `pytest tests/ --tb=short -q` (PostgreSQL `16.16`): **`112 passed in 17.80s`**.
  - Trivy `v0.77.0` (`p22_final_api.json`): **`0 CRITICAL`** (`0` vulnerabilities in `/opt/venv`; remaining `62` HIGH consist of `57` upstream-unfixed Debian `13.8` OS findings and `5` base-image SBOM metadata findings with `PkgPath=None`).
  - Live `docker-compose.production.yml` + `run_playwright_staging.ps1` (`3/3` Playwright E2E) passed against rebuilt image.
