# RaceMind — Phase 24A Owner Approval Record

**Execution Date:** 2026-12-17  
**Branch:** `release/v1.0.0-prep`  
**Preserved Candidate Tag:** `v1.0.0-rc1` (`cf5974e62f2c93852d5c94033d0e27df42d724d4`)

---

## 1. Explicitly Authorized Owner Actions Recorded

The RaceMind owner granted explicit authorization under **Phase 24A (Revised Authorization)** for two bounded actions only:

1. **Security Exception Acceptance (`APR-01` -> `APPROVED`)**
   - **Approval Evidence:** Explicit owner authorization in Phase 24 and Phase 24A (Revised Authorization), recorded in [`OWNER_RELEASE_APPROVAL_REGISTER.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/OWNER_RELEASE_APPROVAL_REGISTER.md) and [`SECURITY_FINDINGS_REGISTER.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/SECURITY_FINDINGS_REGISTER.md).
   - **Accepted Scope (Residual Risk Only):**
     - **Backend API (`racemind-api`):** `57` unfixed Debian `13.8` OS `HIGH` findings (`FixedVersion: none`) and `5` upstream `python:3.13-slim` base SBOM metadata `HIGH` findings (`PkgPath=None`). (`0` `CRITICAL` findings; `pip-audit --skip-editable` reports `0` Python runtime CVEs.)
     - **PostgreSQL (`postgres:16-alpine`):** `CVE-2025-68121` (`CRITICAL`) and `30` `HIGH` findings associated with upstream `/usr/local/bin/gosu` (`Go v1.24.6`).
   - **Technical Status Clarification:** Acceptance does **not** mark any vulnerability as fixed, eliminated, or harmless. All accepted findings remain present in the container scan output unless resolved upstream or removed by selecting Managed PostgreSQL 16 (`APR-08`).

2. **Fast-Forward Release Integration (`APR-02` -> `APPROVED` & Executed)**
   - **Authorized Source:** `security/v1.0.0-remediation` @ `95427208f2cd75bd0500ede60f557c0a5ad34df9` (superseding the earlier `d4cdb94` SHA reference after verifying Phase 24 commit `9542720`).
   - **Authorized Target:** `release/v1.0.0-prep` @ `a6c68ef04ed31b9a98b909f9d242d3f88a740dd5`.
   - **Additional Scope Boundary:** Owner approval did **not** extend to adding a Git remote, pushing branches/tags, running remote CI, provisioning cloud infrastructure, creating production secrets, creating `v1.0.0`, or public deployment. Remaining approval items `#3`–`#12` stay **`PENDING OWNER`**.
