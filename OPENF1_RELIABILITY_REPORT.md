# RaceMind — OpenF1 Reliability Hardening Report (`v1.0.0-rc1`)

**Date:** 2026-12-17  
**Component:** [`OpenF1Adapter`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/ingestion/providers/openf1.py)  
**Test Suite:** [`test_openf1_reliability.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/tests/ingestion/test_openf1_reliability.py)  
**Status:** **VERIFIED**

---

## 1. Summary of Remediation

Phase 19 identified that [`OpenF1Adapter`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/ingestion/providers/openf1.py) executed direct `httpx.AsyncClient.get()` calls in every `fetch_*` method without retry/backoff for HTTP `429` or `503` responses, without split connect/read timeouts, and without response shape validation.

Phase 20 centralized all HTTP requests inside [`OpenF1Adapter._request_json`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/ingestion/providers/openf1.py):

- **Bounded Retries:** `max_retries = 3` (maximum 4 attempts total per logical request; zero infinite loops).
- **Rate-Limit Handling (`429`):** Honors numeric seconds or HTTP-date `Retry-After` headers when present, capped at `max_backoff = 30.0` seconds (falling back to exponential backoff when absent or malformed).
- **Transient Service Errors & Network Timeouts:** Retries HTTP `503`, `httpx.TimeoutException`, and `httpx.ConnectError` using bounded exponential backoff (`backoff_base * 2**attempt`, default `0.5s` base) plus uniform random jitter (`[0.0, 0.25]s`), capped at `max_backoff = 30.0s`.
- **Explicit Connect & Read Timeouts:** `_build_timeout()` derives `httpx.Timeout(timeout=read_timeout, connect=min(read_timeout, connect_timeout), read=read_timeout)` (`timeout = 30.0s`, `connect_timeout = 10.0s`), preserving backward compatibility when callers assign float or `httpx.Timeout` values to `adapter.timeout`.
- **Non-Retryable Client Errors:** Permanent `4xx` responses (`400`, `401`, `403`, `404`, etc.) immediately fail via `res.raise_for_status()` after 1 attempt without sleeping or retrying.
- **No Duplicate Ingestion / Safe Retries:** Read-only `GET` retries only return the single final parsed payload; downstream `IngestionPipeline` deduplication continues to rely on deterministic `source_id` keys.
- **No Fabricated Data on Failure / Invalid Payloads:** Non-JSON bodies (`json.JSONDecodeError` / `ValueError`) and non-list JSON structures (e.g. `dict` error objects) raise `ValueError` rather than synthesizing fallback records.
- **Safe Logging:** Retry warnings log `attempt`, `max_retries`, `path`, `status` or exception class name, and `delay`; query secrets/credentials are never logged.

---

## 2. Automated Reliability Verification

Executed `pytest tests/ingestion/test_openf1_reliability.py -v` and `ruff check`:

- **Ruff:** `All checks passed!`
- **Pytest:** **11 passed in 0.11s** (using `httpx.MockTransport` with `asyncio.sleep` monkeypatched for deterministic instant verification):

| Scenario Required | Test Case(s) | Outcome |
|---|---|---|
| 1. Successful request | `test_openf1_successful_request` | **PASSED** (`calls == 1`, returns JSON list) |
| 2. HTTP `429` with `Retry-After` | `test_openf1_429_respects_retry_after_and_succeeds`, `test_openf1_429_caps_excessive_retry_after` | **PASSED** (honors `2.5s` header; caps `9999s` at `30.0s`) |
| 3. HTTP `503` followed by success | `test_openf1_503_exponential_backoff_then_success` | **PASSED** (`0.5s`, `1.0s` backoff, succeeds on attempt 3) |
| 4. Repeated HTTP `503` until retry limit | `test_openf1_repeated_503_raises_after_retry_limit` | **PASSED** (`calls == 4`, raises `HTTPStatusError(503)`) |
| 5. Connection timeout | `test_openf1_connection_timeout_retries_and_fails_cleanly` | **PASSED** (`ConnectTimeout` retried cleanly and raised) |
| 6. Permanent HTTP `400` / `404` errors | `test_openf1_permanent_4xx_does_not_retry[400]`, `[404]` | **PASSED** (`calls == 1`, immediate `HTTPStatusError`) |
| 7. Invalid provider response | `test_openf1_invalid_provider_response_raises_without_fabrication` (HTML & JSON object) | **PASSED** (`calls == 1`, raises `ValueError`, zero fabrication) |
| 8. Empty response | `test_openf1_empty_response_returns_empty_list` | **PASSED** (returns `[]`) |

---

## 3. Live External Connectivity Probe

Executed `test_openf1.py` against `https://api.openf1.org/v1`:

- `Provider: openf1`, `Championships: ['Formula 1']`, `Caps: ['telemetry', 'strategy', 'live_timing', 'weather']`
- `fetch_meetings()`: **25** meetings retrieved (`Pre-Season Testing`, keys `['season', 'circuit', 'race']`)
- `fetch_drivers()`: **22** drivers retrieved (`NOR`, source `'openf1'`)
- `fetch_sessions("1219")`: **123** sessions retrieved (`Day 1`, `9462`)
- `fetch_laps("9158")`: **1236** laps retrieved
- `fetch_weather("9158")`: **279** weather records retrieved
- Non-existent session (`99999999`): handled (`404` — no retry)
- Forced timeout (`adapter.timeout = 0.0001`): logged 3 retry attempts (`0.52s`, `1.09s`, `2.01s`) and raised `ConnectTimeout` cleanly (`TIMEOUT_TEST_HANDLED: ConnectTimeout`)
- Invalid endpoint: handled (`400` — no retry)

**Verdict:** **VERIFIED**
