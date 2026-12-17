# RaceMind — Phase 27 Owner Decision Register (`₹0` Zero-Cost Redesign)

**Date:** 2026-12-17  
**Baseline:** `release/v1.0.0-prep` @ `dcb0df1aa4457238ebb2ca98bc611cd8a35761dc`  
**Supersedes:** Phase 26 paid infrastructure assumptions (`~$27–$85/mo` DigitalOcean/AWS), replaced per Phase 27 mandatory **`₹0` Zero-Cost Policy**.

> **Governance Rule:** None of the code edits, branch transitions, or external free-tier account deployments below will be executed without explicit owner approval.

---

## Owner Decisions Required

| Decision ID | Decision Topic | Recommended Zero-Cost Option | Alternatives & Trade-Offs | Current Status |
|---|---|---|---|---|
| `DEC-27-01` | **Target Zero-Cost Deployment Mode** | **Architecture A — Full Local Zero-Cost Docker/PostgreSQL 16** (`100%` ML, Monte Carlo, WS `--workers 1`, backups, `₹0`) | **Architecture B — Hybrid Public Showcase** (`Cloudflare Pages` + `Render Free` + `Neon Free`, `₹0`, no CC) — incurs 15m sleep, 512MB RAM cap on heavy ML, 1GB DB cap | **`PENDING OWNER`** |
| `DEC-27-02` | **Authorize `P1`/`P2` Portability & Public Hardening Code Patches** *(needed only if pursuing Architecture B or stricter auth on `/metrics`)* | Authorize applying `DATABASE_URL`/`sslmode=require` (`settings.py`), `VITE_API_URL`/`VITE_WS_URL` (`api.ts`, `useLiveRaceStream.ts`), auth rate limit, `/metrics` admin guard, and `ci.yml` `permissions: contents: read` on `release/v1.0.0-prep` | Keep codebase `dcb0df1` untouched for pure Architecture A local operation | **`PENDING OWNER`** |
| `DEC-27-03` | **Primary Project Branch Governance (`Phase 27` Section 3)** | Keep legacy `main` (`bf9fb28`) preserved cleanly and treat `release/v1.0.0-prep` as intended primary project branch (Strategy C planning direction), OR later reconcile `main` (Strategy B) | Request explicit approval before changing GitHub Settings default branch or merging `main` | **`PENDING OWNER`** |
| `DEC-27-04` | **Accept Zero-Cost OpenF1 Boundary** | Operate strictly on **OpenF1 Free Historical (`2023+`, `<= 3 req/s`, `<= 30 req/min`) + DemoAdapter** (`₹0`); active real-time session streaming remains `UNAVAILABLE` unless demo/replay | Paid OpenF1 Sponsor tier (`€9.90/mo`) — **rejected under ₹0 rule** | **`PENDING OWNER`** |
| `DEC-27-05` | **Approve Phase 27 Docs Commit & Remote Push** | Commit `docs/phase_27_zero_cost/*` onto `release/v1.0.0-prep` and push to `origin` after review | Keep documentation local only | **`PENDING OWNER`** |
| `DEC-27-06` | **Local Backup Schedule Execution & `v1.0.0` Tagging** | Set up local `pg_dump -Fc` schedule + quarterly `pg_restore` drill; keep `v1.0.0` tag held until owner authorizes final cutover | Manual pre-change dumps only | **`PENDING OWNER`** |
