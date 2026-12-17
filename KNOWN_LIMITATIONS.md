# Known Limitations & Security Exceptions — RaceMind (`v1.0.0` Gate)

**Date:** 2026-12-17  
**Branch:** `security/v1.0.0-remediation` (`v1.0.0-rc1` @ `cf5974e` & `aa89f67` preserved)

1. **Single-Worker WebSocket State (`--workers 1`):** `LiveConnectionManager`, `LiveEventBus`, and live replay clocks maintain state in process memory. Horizontal scaling / `--workers > 1` remains disabled until backed by external pub/sub post-`v1.0.0` ([`WEBSOCKET_PRODUCTION_READINESS.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/WEBSOCKET_PRODUCTION_READINESS.md)).
2. **`F2Adapter` and `WECAdapter` Provider Contracts Only:** External live ingestion supports `OpenF1` (Formula 1) and explicitly labeled `DemoAdapter`; `F2Adapter` and `WECAdapter` return empty lists cleanly.
3. **Remote GitHub Actions CI & Git Remote Pending:** No Git remote is configured locally (`git remote -v` empty), so remote CI execution in `.github/workflows/ci.yml` is **BLOCKED** pending repository setup and push authorization.
4. **Unfixed Upstream Debian `13.8` & Base SBOM Metadata (`racemind-api`):** Trivy reports `57` HIGH OS CVEs with `FixedVersion = ""` in upstream Debian `trixie` (`util-linux`, `curl`, `libsqlite3`, `krb5`, `ncurses`, `systemd`, `dpkg`, `libacl1`, `perl-base`) plus `5` HIGH `PkgPath=None` entries (`setuptools 70.3.0`, `urllib3 2.7.0`, `msgpack 1.1.2`) from `python:3.13-slim`'s upstream SBOM metadata (`pip-audit` shows **`0`** vulnerabilities in runtime `/opt/venv`). Formal exception tracking in [`CI_SECURITY_GATE_REPORT.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/CI_SECURITY_GATE_REPORT.md).
5. **Upstream `postgres:16-alpine` `gosu` Binary Findings:** `CVE-2025-68121` (`CRITICAL`, `crypto/tls` resumption) + `30` `HIGH` Go `stdlib v1.24.6` advisories reside solely inside `/usr/local/bin/gosu` (`NOT EXPLOITABLE WITH EVIDENCE`: PID 1 UID-switch helper with zero network/TLS I/O on internal network; inapplicable if deploying Managed PostgreSQL 16).
6. **Edge TLS Proxy, HSTS/CSP & Auth Rate Limiting Pending Infrastructure:** Application containers expect an upstream TLS 1.2/1.3 reverse proxy/LB handling `https://`/`wss://`, `Strict-Transport-Security`, CSP, `/api/v1/auth/*` IP rate limiting, and `/api/v1/metrics` IP restriction ([`PRODUCTION_SECURITY_PLAN.md`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/PRODUCTION_SECURITY_PLAN.md)).
7. **Frontend Token Storage & Non-Blocking Oxlint Advisories:** Bearer JWT uses browser `localStorage` (`ACCESS_TOKEN_EXPIRE_MINUTES=30`); `oxlint` reports `0` errors and `16` non-blocking React advisories (`42` files).
8. **Host Windows PostgreSQL `19.0`:** Untested and unused; production target is containerized or managed PostgreSQL `16`.

---

## Resolved in Phase 22 (Removed from Limitations)

- **`python-jose==3.5.0` & `ecdsa==0.19.2` Advisories:** Eliminated cleanly via `PyJWT 2.15.1` migration (`pip-audit = 0`).
- **Frontend/Nginx Image Vulnerabilities (`126` -> `0`):** Eliminated via `nginxinc/nginx-unprivileged:alpine3.23` (`apk upgrade --no-cache`, `USER 101`).
- **Container Image CVE Scanning:** Executed and verified via Trivy `v0.77.0` + CycloneDX SBOM export.
