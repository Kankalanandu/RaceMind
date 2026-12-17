# RACEMIND SRS — CHAPTER 13: REAL-TIME WEBSOCKET STREAMING & LIVE EVENT ARCHITECTURE

## 1. Executive Summary & Transport Layer Design

Phase 13 establishes a high-throughput, low-latency **WebSocket Real-Time Streaming** layer for RaceMind. While Phase 11 introduced the Mission Control engine and Phase 12 eliminated product gaps across Circuits, Admin, and Research, live data consumption previously relied on client-side HTTP polling.

The WebSocket layer serves strictly as an **authenticated, structured transport mechanism**, decoupling event generation from presentation while preserving canonical database models and the Mission Control intelligence engine:

```text
               ┌────────────────────────┐
               │    Race Data Sources   │
               └───────────┬────────────┘
                           │
                           ▼
               ┌────────────────────────┐
               │ Mission Control Engine │
               └───────────┬────────────┘
                           │
                           ▼
               ┌────────────────────────┐
               │     Live Event Bus     │
               └───────────┬────────────┘
                           │
                           ▼
               ┌────────────────────────┐
               │ Live Connection Manager│
               └───────────┬────────────┘
                           │
             ┌─────────────┴─────────────┐
             ▼                           ▼
      WebSocket Client A          WebSocket Client B
             │                           │
             ▼                           ▼
   Live Race Intelligence UI    Live Race Intelligence UI
```

---

## 2. WebSocket Endpoints & Handshake

### 2.1 Route Locations
- Primary Endpoint: `/ws/live`
- API v1 Alias: `/api/v1/ws/live`

### 2.2 Connection Lifecycle
1. **TCP Handshake & Upgrade**: Standard HTTP 101 Switching Protocols.
2. **Authentication Verification**:
   - Query Parameter Handshake: `ws://<host>/ws/live?token=<jwt_access_token>`.
   - Post-Connect Envelope: `{"type": "authenticate", "token": "<jwt_access_token>"}` for headless/API clients.
   - Forged, expired, or inactive credentials immediately terminate with WebSocket Close Code `1008 (Policy Violation)`.
3. **Connection Registration**:
   - Connection registered with `LiveConnectionManager`.
   - Dedicated asynchronous bounded queue (`maxsize=100`) instantiated per client.
   - Initial `connection_status` envelope dispatched: `{"status": "connected", "authenticated": true, "user_email": "..."}`.
4. **Subscription & Snapshot**:
   - Client issues `subscribe` message scoped to target session: `{"type": "subscribe", "session_id": 1, "driver_1": "VER", "driver_2": "HAM"}`.
   - Server returns complete `initial_snapshot` envelope immediately.
5. **Incremental Streaming**:
   - Real-time `timing_update`, `session_status`, `race_control`, `pit_alerts`, and `telemetry_update` broadcast as the race unfolds.
6. **Heartbeat & Liveness**:
   - Client pings every 15s (`{"type": "ping", "client_time": <ms>}`); server responds with `{"type": "pong", ...}`.
7. **Disconnect & Cleanup**:
   - `WebSocketDisconnect` cleanly unbinds subscribers, terminates sender loops, and drains queues without memory leaks.

---

## 3. Versioned Event Contract & Schemas

All server-to-client messages adhere to a structured, versioned envelope:

```json
{
  "version": "1",
  "type": "timing_update",
  "event_id": "8f3b207a-42c1-4821-b4f0-464a938be982",
  "timestamp": "2026-09-22T13:50:00.123456Z",
  "session_id": 1,
  "sequence": 1042,
  "payload": {
    "timing_tower": []
  }
}
```

### 3.1 Event Catalog

| Event Type | Direction | Description |
|---|---|---|
| `connection_status` | Server $\to$ Client | Connection state, authentication status, and user email. |
| `initial_snapshot` | Server $\to$ Client | Full race state (session, tower, flags, pit alerts, telemetry comparison). |
| `timing_update` | Server $\to$ Client | Delta updates to timing tower (positions, gaps, intervals, sector status). |
| `session_status` | Server $\to$ Client | Replay clock tick, track status (GREEN, SC, VSC, RED), air/track temperature. |
| `race_control` | Server $\to$ Client | Race control directives, safety car alerts, yellow flag incidents. |
| `pit_alert` | Server $\to$ Client | Strategic pit window notifications and real-time undercut threats. |
| `telemetry_update`| Server $\to$ Client | Real-time sampled speed, throttle, brake, and speed delta comparison. |
| `ping` / `pong` | Bidirectional | Connection latency measurement and keepalive. |
| `error` | Server $\to$ Client | Structured error code (`UNAUTHORIZED`, `SESSION_NOT_FOUND`, `INVALID_PAYLOAD`). |

---

## 4. Backpressure & Queue Saturation Policy

To prevent slow consumers from exhausting server memory, `LiveConnectionManager` enforces a bounded per-client queue:
- **Maximum Buffer**: 100 queued envelopes per connection.
- **Eviction Strategy**: When a slow client's queue fills, the oldest stale message is popped (`send_queue.get_nowait()`) to make room for the latest race telemetry.
- **Metric Tracking**: Every dropped message increments `stats["dropped_messages"]` for real-time observability.

---

## 5. Reconnection & HTTP Polling Fallback

The client architecture ensures uninterrupted mission control visibility through automatic state machine transitions:

```text
               ┌───────────────────────┐
               │    CONNECTING / WS    │
               └───────────┬───────────┘
                           │
                 Connected │ Failed / Disconnected
                           ▼
               ┌───────────────────────┐         Reconnect
               │      LIVE (WS)        │ ────────────────────────┐
               └───────────┬───────────┘                         │
                           │ Disconnect                          │
                           ▼                                     ▼
               ┌───────────────────────┐   Restored    ┌───────────────────────┐
               │  POLLING FALLBACK     │ ───────────── │      LIVE (WS)        │
               │   (HTTP 2.5s loop)    │               │  (Stop HTTP Polling)  │
               └───────────────────────┘               └───────────────────────┘
```

1. **Reconnection Strategy**:
   - Bounded exponential backoff with jitter:
     $$\Delta t = \min\left(10000\text{ms}, 1000\text{ms} \times 1.5^{\text{attempt}}\right) + \text{Uniform}(0, 500\text{ms})$$
2. **Fallback Activation**:
   - If the WebSocket closes or fails, the frontend sets status to `POLLING FALLBACK`.
   - The verified 2.5-second HTTP polling loop (`/live/sessions/{id}/...`) activates immediately.
   - An amber notice banner is displayed in the UI with a "Resync" action.
3. **Recovery**:
   - When WebSocket connectivity recovers, the client receives a fresh `initial_snapshot`.
   - Status switches to `LIVE`, and HTTP polling is immediately deactivated.

---

## 6. Observability & Performance Telemetry

The platform tracks real-time streaming metrics accessible via `GET /api/v1/live/ws-metrics` and integrated into `GET /api/v1/metrics`:

```json
{
  "total_connections_attempted": 12,
  "successful_connections": 10,
  "rejected_connections": 2,
  "active_connections": 1,
  "messages_sent": 84,
  "dropped_messages": 0,
  "broadcast_count": 18,
  "disconnects": 9,
  "subscribed_sessions_count": 1
}
```
