# Known Limitations — RaceMind (`v1.0.0` Release Preparation)

**Date:** 2026-12-17  
**Baseline Release Candidate:** `v1.0.0-rc1` (`cf5974e`)

The following limitations are verified, documented, and require explicit acceptance under **Option B — Release Approval Recommended With Accepted Limitations**:

1. **Single-Worker WebSocket State (`--workers 1`)**: [`LiveRaceService`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/service.py), [`LiveConnectionManager`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/connection_manager.py), and [`LiveEventBus`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/event_bus.py) maintain connection registries, replay clocks, and sequence counters in process memory. [`apps/api/Dockerfile`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/Dockerfile) pins `--workers 1`; horizontal scaling or `--workers > 1` must NOT be enabled until backed by shared pub/sub and state (see [`WEBSOCKET_PRODUCTION_READINESS.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/WEBSOCKET_PRODUCTION_READINESS.md)).
2. **`F2Adapter` and `WECAdapter` Coverage**: `F2Adapter` and `WECAdapter` implement provider contracts only; live external ingestion is supported strictly for `OpenF1` (Formula 1) and the explicitly provenance-labeled `DemoAdapter`.
3. **Remote GitHub Actions CI Not Executed**: No Git remote is configured locally (`git remote -v` empty), so [`.github/workflows/ci.yml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.github/workflows/ci.yml) is **BLOCKED — REMOTE CI NOT EXECUTED** (all constituent checks passed locally). Playwright E2E and `pip-audit` are executed locally rather than as gated remote CI workflow jobs.
4. **Python Dependency Residual Advisories (`python-jose` / `ecdsa`)**: `pip-audit` reports `PYSEC-2026-4298` (`python-jose==3.5.0`) and `PYSEC-2026-1325` (`ecdsa==0.19.2`), neither of which currently has an upstream fix. RaceMind is unaffected at runtime because JWT operations strictly enforce symmetric `HS256` (`algorithms=[settings.ALGORITHM]`) with >=32-byte `SECRET_KEY`. Planned post-`v1.0.0` migration to `PyJWT >= 2.15.0` is documented in [`DEPENDENCY_SECURITY_AUDIT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/DEPENDENCY_SECURITY_AUDIT.md).
5. **Container OS-Layer CVE Scanning**: No local container vulnerability scanner (`trivy`, `grype`, `docker-scout`) was installed, so base image OS layers (`python:3.13-slim`, `nginxinc/nginx-unprivileged:1.27-alpine`, `postgres:16-alpine`) are pinned to minor/major tags rather than SHA256 digests and OS-layer CVE scanning is **NOT VERIFIED**.
6. **Host Windows PostgreSQL `19.0` vs. Containerized PostgreSQL `16.16`**: Staging and tests validate against `postgres:16-alpine` (`16.16`); host `postgresql-x64-19` authentication remains untested and unused by the Docker deployment stack.
7. **Frontend Token Storage & Non-Blocking Oxlint Advisories**:
   - Bearer JWT is stored in `localStorage` (`apps/web/src/lib/api.ts`), relying on CSP/security headers and `ACCESS_TOKEN_EXPIRE_MINUTES=30`.
   - `oxlint` reports `0 errors` and `16` non-blocking warnings (`15` React Compiler `set-state-in-effect` advisories and `1` `only-export-components` Fast Refresh advisory in `ChampionshipContext.tsx`).
8. **Release Tag Pending Authorization**: Prepared changes will be committed on release branch `release/v1.0.0-prep`; creating tag `v1.0.0`, pushing to remote, and deploying to production remain held pending explicit operator authorization.

---

## Resolved Since Phase 19

- **OpenF1 HTTP `429` / `503` Retry & Timeout Hardening**: Resolved in Phase 20 via [`OpenF1Adapter._request_json`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/ingestion/providers/openf1.py) (`11/11` reliability tests + live probe).
- **Web-to-API Gateway Outage Probe (`504`/`502`)**: Resolved and verified in Phase 20 (`proxy_connect_timeout 5s` in [`apps/web/nginx.conf`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/nginx.conf), failing fast on API stop and recovering cleanly on `start api`).
- **Python `pip-audit` Execution & Remediation**: Resolved in Phase 20 (`pip-audit` executed; `25` findings reduced to `3` non-exploitable upstream advisories).
