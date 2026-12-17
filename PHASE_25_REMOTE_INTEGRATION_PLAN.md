# RaceMind — Phase 25 Safe Remote Integration Plan

**Date:** 2026-12-17  
**Remote URL:** `https://github.com/Kankalanandu/RaceMind.git`  
**Local Release Commit (`release/v1.0.0-prep`):** `f78eb30` (with merged code at `9542720`)  
**Remote `main` Commit (Preserved):** `bf9fb288306c2a0d47b09f552218f9dedfc28313`  
**Execution Status:** **HELD — AWAITING EXPLICIT OWNER AUTHORIZATION** (No remote added; nothing pushed)

---

## 1. Proposed Remote Branch Strategy (Non-Destructive)

1. **Preserve `origin/main` completely untouched** at `bf9fb288306c2a0d47b09f552218f9dedfc28313` (never force-push, reset, or overwrite `main`).
2. **Add `origin` remote** pointing to `https://github.com/Kankalanandu/RaceMind.git` and fetch remote refs (`git fetch origin`).
3. **Create a clean release branch from the verified local release commit** (`release/v1.0.0-prep`, optionally creating/updating after committing Phase 25 docs if requested, or pushing exact `f78eb30` directly as `release/v1.0.0-prep`) and push it to `origin`:
   - Pushing `release/v1.0.0-prep` creates `origin/release/v1.0.0-prep` without affecting `origin/main`.
   - Because `.github/workflows/ci.yml` triggers on `push` to `'release/**'`, pushing `release/v1.0.0-prep` immediately executes the remote GitHub Actions CI pipeline (`backend`, `frontend`, `docker`, `e2e`).
4. **Optionally push `v1.0.0-rc1` (`cf5974e`)** only if explicitly included in owner push authorization (does not create `v1.0.0`).
5. **Defer `origin/main` integration until CI passes:** Once `origin/release/v1.0.0-prep` is green in GitHub Actions, owner chooses between:
   - **Option A (Preserves remote `main` commit `bf9fb28` via PR-ready branch):** Create a separate integration branch from `release/v1.0.0-prep`, run `git merge origin/main --allow-unrelated-histories` resolving `README.md` (`--ours`, keeping the RaceMind README), push that integration branch, and merge into `main` via Pull Request.
   - **Option B (Owner explicitly updates default branch):** Make `release/v1.0.0-prep` (or merged `master`) the active default branch in GitHub Settings without deleting `main` until reviewed.

---

## 2. Exact Pending Commands (Do Not Execute Until Authorized)

```bash
# Step 1: Configure origin remote (NO credentials in URL)
git remote add origin https://github.com/Kankalanandu/RaceMind.git
git remote -v

# Step 2: Fetch and inspect remote refs read-only without modifying local branches
git fetch origin
git branch -a
git log --oneline origin/main -5

# Step 3: Verify exact relationship between origin/main (bf9fb28) and local release/v1.0.0-prep
git merge-base origin/main release/v1.0.0-prep || echo "No common ancestor (unrelated histories as expected)"

# Step 4: Ensure checkout on verified release branch (or branch created from f78eb30)
git checkout release/v1.0.0-prep
git rev-parse HEAD   # Verify f78eb30 (or commit including Phase 25 docs if authorized)

# Step 5: Push release branch ONLY (preserves origin/main untouched; triggers CI on release/**)
git push -u origin release/v1.0.0-prep

# Optional (only if owner also authorizes pushing the preserved RC tag):
# git push origin v1.0.0-rc1
```

> **Hard Safety Rules:**
> - **NEVER** run `git push --force` or `git push -f`.
> - **NEVER** push directly to `origin/main`.
> - **NEVER** create or push `v1.0.0` until remote CI passes and `APR-11` is explicitly approved.
