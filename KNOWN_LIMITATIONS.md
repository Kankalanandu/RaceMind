# Known Limitations — RaceMind (`v1.0.0-rc1`)

As of Phase 18 Production Release Certification, the following known limitations apply:

1. **Docker & Container Runtime Not Verified Locally**: The host machine used for release verification does not have Docker installed, so `docker compose up` and container image builds (`apps/api/Dockerfile`, `infrastructure/docker/docker-compose.yml`) are unverified in this environment and must be validated in CI/staging.
2. **PostgreSQL Not Verified Locally**: Local database release tests and API smoke tests executed against SQLite (`ENVIRONMENT=test`) because no local PostgreSQL instance is running. Migration `7afefdf6c436` was updated with explicit named constraints and ordered DDL for PostgreSQL compatibility, but staging deployment must run `alembic upgrade head` against PostgreSQL before cutover.
3. **External Provider Connectivity (`OpenF1` / `F2` / `WEC`)**: Live external ingestion from OpenF1 was not tested against the live network in this verification run; F2 and WEC remain provider-contract implementations without fabricated data.
4. **Frontend React Hook / Compiler Lint Warnings**: `oxlint` reports `0 errors` and `35 warnings` (mostly `react/set-state-in-effect` and `react-hooks/exhaustive-deps` in data-fetching `useEffect` hooks). These are non-blocking and do not break compilation or runtime, and should be refactored incrementally when adopting React Query / SWR or React Compiler optimizations.
5. **Frontend Automated Unit/E2E Browser Tests**: Frontend verification covers `oxlint`, strict TypeScript compilation (`tsc -b`), and Vite production bundling; dedicated Vitest/Playwright UI tests are not yet part of the repository suite.
6. **Upstream Starlette/FastAPI TestClient Deprecation Warnings**: `pytest` emits 2 upstream warnings from `fastapi.testclient` / `starlette.testclient` (`httpx` / `anyio.abc.BlockingPortal`), external to RaceMind source code.
