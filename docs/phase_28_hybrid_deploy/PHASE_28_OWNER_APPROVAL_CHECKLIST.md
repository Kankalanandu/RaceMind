# RaceMind — Phase 28 Owner Approval Checklist & File-by-File Review

**Purpose:** Present every modified/added file in the uncommitted local working tree for explicit owner review prior to staging, committing, pushing, or executing external free-tier deployment.  
**Governance Status:** **STOPPED FOR OWNER REVIEW — ZERO FILES STAGED OR COMMITTED, ZERO PUSHES, ZERO CLOUD ACCOUNTS CREATED.**

---

## 1. Complete Uncommitted File Inventory (For Owner Review)

### A. Phase 28 Code & Deployment Config Changes
| File | Purpose of Change |
|---|---|
| [`packages/config/racemind_config/settings.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/packages/config/racemind_config/settings.py) | Add `DATABASE_URL`, `DIRECT_DATABASE_URL` (`alembic_database_url`), `POSTGRES_SSLMODE` (auto-enforce `sslmode=require` on remote DB hosts), conservative pool settings (`5+5`, `recycle=300`), and auth rate-limit settings. |
| [`apps/api/src/database.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/database.py) | Consume configurable pool settings and sanitize startup failure log hostnames without credentials. |
| [`apps/api/alembic/env.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/alembic/env.py) | Use `settings.alembic_database_url` (preferring non-pooled direct connection for migrations). |
| [`apps/api/src/core/rate_limit.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/core/rate_limit.py) | *(New)* Thread-safe process-local sliding-window rate limiter returning HTTP `429` + `Retry-After`. |
| [`apps/api/src/api/v1/endpoints/auth.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/api/v1/endpoints/auth.py) | Apply `rate_limit_login` and `rate_limit_register` dependencies. |
| [`apps/api/src/main.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/main.py) | Gate `/api/v1/metrics` behind `Depends(get_current_superuser)`. |
| [`apps/api/src/api/v1/endpoints/live.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/api/v1/endpoints/live.py) | Gate `/api/v1/live/ws-metrics` behind `Depends(get_current_superuser)`. |
| [`apps/api/src/live/ws_endpoint.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/ws_endpoint.py) | Reject `?token=` query params (`1008`), require post-connect `authenticate` frame before `subscribe`/`request_snapshot`. |
| [`apps/api/Dockerfile`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/Dockerfile) | Read `${PORT:-8000}` dynamically in `HEALTHCHECK` & `CMD` (`--workers 1` preserved). |
| [`render.yaml`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/render.yaml) | *(New)* Render Free web service blueprint (`runtime: python`, `plan: free`, single worker, `/api/v1/ready`, no paid DB). |
| [`.env.example`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/.env.example), [`apps/web/.env.example`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/.env.example) | Updated env templates with `DATABASE_URL`/`DIRECT_DATABASE_URL`, rate limits, `VITE_API_URL`, `VITE_WS_URL` (placeholders only). |
| [`apps/web/src/lib/env.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/lib/env.ts) | *(New)* Shared API & WebSocket URL resolver + HTTPS/mixed-content validation + strict `VITE_REQUIRE_EXPLICIT_API` check. |
| [`apps/web/src/lib/api.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/lib/api.ts), [`ChampionshipContext.tsx`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/contexts/ChampionshipContext.tsx), `AIInsights.tsx`, `Predictions.tsx`, `Simulation.tsx`, `Strategy.tsx`, `Telemetry.tsx` | Use shared `getApiBaseUrl()` instead of scattered hardcoded strings. |
| [`apps/web/src/hooks/useLiveRaceStream.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/hooks/useLiveRaceStream.ts) | Use `getWebSocketUrl()` and authenticate via post-connect `authenticate` envelope (zero `?token=` in URL). |
| `apps/api/tests/*` & `apps/web/tests/env.test.ts` & `apps/web/e2e/staging.spec.ts` | Updated & new tests for auth rate limits, metrics RBAC, WS security, `DATABASE_URL`/SSL, frontend env resolution, SPA deep-link reload, zero `?token=` WS URLs. |

### B. Documentation Added / Updated (Uncommitted)
- **Phase 26 (`PHASE_26_*.md`, root):** Infrastructure plans comparing paid DigitalOcean/AWS hosts — **status:** superseded on cost direction by Phase 27/28 `₹0` policy; retained untouched for historical audit trail.
- **Phase 27 (`docs/phase_27_zero_cost/`):** Complete `₹0` cost audit, free provider comparison, backup/security/migration plans (`PHASE_27_FINAL_VALIDATION_REPORT.md` reflected pre-Phase 28 `dcb0df1` state; retained untouched for historical continuity alongside Phase 28's implementation docs).
- **Phase 28 (`docs/phase_28_hybrid_deploy/`):** All 9 Phase 28 implementation, security, budget, compatibility, rollback, and manual deployment documents (`PHASE_28_*.md`).
- **Consolidated Validation Ledger:** [`INTEGRATED_RELEASE_VALIDATION.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/INTEGRATED_RELEASE_VALIDATION.md) updated locally with Phase 28 post-hardening verification results across Phases 24A–28.

---

## 2. Explicit Approvals Needed Before Next Step

1. **Code & Docs Commit Approval:** Authorize staging and committing the reviewed changes onto `release/v1.0.0-prep`.
2. **GitHub Push Approval:** Authorize `git push origin release/v1.0.0-prep` so GitHub Actions CI verifies Phase 28 remotely (leaving `origin/main` untouched unless separate `main` reconciliation is approved).
3. **Manual Cloud Deployment Execution:** Owner manually creates/configures **Neon Free**, **Render Free**, and **Cloudflare Pages Free** per [`PHASE_28_PUBLIC_DEPLOYMENT_RUNBOOK.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/docs/phase_28_hybrid_deploy/PHASE_28_PUBLIC_DEPLOYMENT_RUNBOOK.md) (never adding billing or paid tiers).
4. **Final `v1.0.0` Tagging:** Held until remote CI & live free-tier smoke verification succeed and owner grants explicit tag approval.
