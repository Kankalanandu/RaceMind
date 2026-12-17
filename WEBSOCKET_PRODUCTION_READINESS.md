# RaceMind — WebSocket & Scaling Readiness (`v1.0.0-rc1`)

**Date:** 2026-12-17  
**Components Reviewed:**
- [`LiveConnectionManager`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/connection_manager.py)
- [`LiveEventBus`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/event_bus.py)
- [`ws_endpoint.py`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/ws_endpoint.py)
- [`LiveRaceService`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/service.py)
- [`useLiveRaceStream.ts`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/src/hooks/useLiveRaceStream.ts)
- [`apps/api/Dockerfile`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/Dockerfile) & [`apps/web/nginx.conf`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/nginx.conf)

**Status:** **VERIFIED (Single-Worker Deployment Configuration)**

---

## 1. Current Single-Worker Architecture & Deployment Preservation

The production API container startup command in [`apps/api/Dockerfile`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/Dockerfile) explicitly enforces a single Uvicorn worker:

```sh
alembic upgrade head && exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 1
```

This matches the in-memory architecture of the live subsystem:
- [`LiveConnectionManager`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/connection_manager.py) stores active sockets (`_connections`), session subscriptions (`_session_subscribers`), and counters (`stats`) in process memory.
- [`LiveEventBus`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/api/src/live/event_bus.py) stores per-session monotonic sequence counters (`_sequences`) in process memory and dispatches directly to the local `connection_manager`.
- Replay/tick progression and live state tracking reside inside the process singleton `live_race_service`.
- Nginx reverse proxy ([`apps/web/nginx.conf`](file:///C:/Users/kanka/.gemini/antigravity/scratch/racemind/apps/web/nginx.conf)) forwards `/ws/` to `http://api:8000/ws/` with `Upgrade` and `Connection "upgrade"` headers.

**Release Constraint:** `--workers` MUST remain `1` in `v1.0.0`. Increasing Uvicorn workers or scaling `api` replicas horizontally without a shared pub/sub broker would split WebSocket clients across processes and break broadcast delivery and sequence consistency. No Redis dependency is introduced for `v1.0.0`.

---

## 2. Lifecycle, Reliability & Safety Verification

| Capability | Implementation | Verification Status |
|---|---|---|
| **Authentication** | JWT verified on query parameter (`?token=`) or inbound `authenticate` envelope using explicit `algorithms=[settings.ALGORITHM]` (`HS256`); invalid/expired tokens close with `WS_1008_POLICY_VIOLATION`. | **VERIFIED** (`test_websocket.py`) |
| **Connection & Cleanup** | `LiveConnectionManager.register_connection()` initializes per-client `asyncio.Queue(maxsize=100)` and dedicated `_sender_loop`; `disconnect()` marks client inactive, removes session subscriptions, pushes sentinel `None`, cancels sender task, and decrements `active_connections`. | **VERIFIED** (`connection_manager.py`, `ws_endpoint.py`) |
| **Heartbeat (Ping / Pong)** | Inbound `ping` updates `last_heartbeat` and responds with server `pong` envelope (`client_time` + timestamp); client sends pings every `15000ms` (`useLiveRaceStream.ts`). | **VERIFIED** (`test_ws_ping_pong_heartbeat`) |
| **Backpressure Control** | When a slow consumer fills its bounded queue (`max_queue_size`), `enqueue_message()` evicts the oldest stale queued envelope and increments `dropped_messages` rather than exhausting server memory. | **VERIFIED** (`test_ws_backpressure_and_queue_drop`) |
| **Session Scoping** | Subscriptions require authenticated socket and existing `RaceSession`; broadcasts only reach sockets in `_session_subscribers[session_id]`. | **VERIFIED** (`test_ws_session_scoping`) |
| **Provider Outage & Unavailable Telemetry** | `LiveRaceService.get_telemetry_comparison()` returns `status="UNAVAILABLE", provenance="UNKNOWN"` when telemetry (<20 samples) or circuit length is unavailable, `provenance="DEMO"` for Demo data, and `provenance="REAL"` for observed data — never synthesizing fake streams. | **VERIFIED** (`live/service.py`, telemetry regression tests) |
| **Client Reconnection & Fallback** | On WebSocket error/close, `useLiveRaceStream.ts` clears heartbeat timer, activates `'POLLING FALLBACK'` (2.5s HTTP polling in `LiveRaceIntelligence.tsx`), reconnects with bounded exponential backoff (`min(10000, 1000 * 1.5**attempt) + random * 500`), and sends `request_snapshot` if sequence gaps occur. | **VERIFIED** (`useLiveRaceStream.ts`, code review) |

---

## 3. Accepted Operational Limits for `v1.0.0`

- **Concurrency ceiling:** Bound to a single async Uvicorn worker event loop (suitable for staging and single-node deployments; exact load-test saturation threshold has not been benchmarked).
- **Restart recovery:** If the `api` container restarts, active WebSocket connections drop temporarily; connected browsers transition to HTTP polling fallback and automatically re-subscribe once `/api/v1/ready` recovers. In-memory replay sequences reset to `0` on process restart and browsers receive a fresh `initial_snapshot`.

---

## 4. Future Multi-Worker Architecture Proposal (Post-`v1.0.0`, Informational)

When horizontal API scaling or multiple Uvicorn workers (`--workers > 1`) becomes required after `v1.0.0`:

1. **Shared Pub/Sub Broker:** Back `LiveEventBus` with Redis Pub/Sub (or Redis Streams) so any API worker handling an HTTP `/tick` or ingestion update publishes session events to all API worker instances holding subscriber sockets.
2. **External Sequence & Replay State:** Move per-session monotonic sequence counters and transient replay cursors out of process-local memory into PostgreSQL or Redis.
3. **Worker-Scoped Connection Registry:** Retain `LiveConnectionManager` locally per worker for OS socket ownership while subscribing each worker only to active local `session_id` channels on the broker.
