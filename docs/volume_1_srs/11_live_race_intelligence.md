# RACEMIND SRS — CHAPTER 11: LIVE RACE INTELLIGENCE & MISSION CONTROL ENGINE

## 1. Executive Summary & Purpose

Phase 11 introduces the **Live Race Intelligence & Mission Control Engine** to the RaceMind platform. In modern motorsport engineering, telemetry streams, tire degradation curves, pit stop loss models, and machine learning predictions exist ultimately to inform real-time decision-making during an active race weekend.

The Live Race Intelligence system synthesizes all upstream canonical data layers into a synchronized, low-latency command dashboard. It presents pit wall engineers, strategists, and analytics researchers with a unified live timing tower, gap and interval tracking, dynamic micro-sector split grading, tire degradation and pit window alerts, head-to-head telemetry comparison HUDs, and deterministic session replay controls.

---

## 2. Timing Tower Architecture & Mathematical Formulations

```text
               +-------------------------------------------+
               |        Canonical Laps & Stints DB         |
               +-------------------------------------------+
                                     │
                                     ▼
               +-------------------------------------------+
               |          LiveRaceService Engine           |
               +─────────────────────┬─────────────────────+
                                     │
         ┌───────────────────────────┼───────────────────────────┐
         ▼                           ▼                           ▼
┌──────────────────┐       ┌──────────────────┐        ┌──────────────────┐
│   Timing Tower   │       │   Sector Split   │        │ Undercut Radar   │
│   Gaps / Gaps    │       │ PURPLE / GREEN   │        │ Threat Detection │
└──────────────────┘       └──────────────────┘        └──────────────────┘
```

### 2.1 Driver Classification & Position Sorting
At any active session lap $L_{\text{current}}$, participating cars are classified using strict multi-tier ordering:
1. **Primary Key**: Number of completed laps ($N_{\text{completed}}$), sorted in descending order:
   $$\text{Pos}_a < \text{Pos}_b \iff N_{\text{completed}, a} > N_{\text{completed}, b}$$
2. **Secondary Key**: Total cumulative elapsed duration ($T_{\text{cum}}$), sorted in ascending order:
   $$T_{\text{cum}} = \sum_{k=1}^{N_{\text{completed}}} t_{\text{lap}, k}$$
   $$\text{Pos}_a < \text{Pos}_b \iff T_{\text{cum}, a} < T_{\text{cum}, b} \quad (\text{when } N_a = N_b)$$

### 2.2 Relative Interval & Gap Calculations
- **Gap to Leader ($\Delta_{\text{leader}}$)**:
  $$\Delta_{\text{leader}, i} = T_{\text{cum}, i} - T_{\text{cum}, 1}$$
  For $i=1$, $\Delta_{\text{leader}, 1} = 0.000\text{s}$.
- **Interval to Car Ahead ($\Delta_{\text{ahead}}$)**:
  $$\Delta_{\text{ahead}, i} = T_{\text{cum}, i} - T_{\text{cum}, i-1}$$
  When $\Delta_{\text{ahead}, i} \le 1.000\text{s}$, the vehicle enters the **DRS Activation Envelope**, triggering a visual detection badge on the timing tower.

### 2.3 Micro-Sector Classification Invariants
For each sector $s \in \{1, 2, 3\}$ of lap $L$:
- **Session Overall Fastest ($\text{PURPLE}$)**:
  $$t_{\text{sector}, s, i} \le \min_{j} \{ t_{\text{sector}, s, j} \} + 0.005\text{s}$$
- **Personal Best ($\text{GREEN}$)**:
  $$t_{\text{sector}, s, i} \le \min_{k \le L} \{ t_{\text{sector}, s, i, k} \} + 0.010\text{s}$$
- **Standard Split ($\text{YELLOW}$)**:
  $$t_{\text{sector}, s, i} > \text{Personal Best} + 0.010\text{s}$$

### 2.4 Stint & Tire Age Progression
For driver $i$ on current lap $L_{\text{current}}$ within stint $S$:
$$\text{Age}_{\text{tyre}} = \max\left(1, L_{\text{current}} - L_{\text{start}, S} + 1 + \text{Age}_{\text{initial}}\right)$$

---

## 3. Strategic Undercut & Pit Window Engine

The Live Mission Control engine monitors pit windows and identifies impending undercut hazards before they materialize on track.

### 3.1 Pit Stop Delta Invariant
- **Standard Green Flag Pit Loss**: $\Delta t_{\text{pit, green}} \approx 21.5\text{s}$
- **VSC / Safety Car Pit Loss Discount**: $\Delta t_{\text{pit, neutralized}} \approx 11.2\text{s}$

### 3.2 Undercut Threat Detection Algorithm
For any car at position $i$ holding track position over trailing car $i+1$:
1. If interval $\Delta_{\text{ahead}, i+1} < 2.8\text{s}$ and the leading car's tire age exceeds 15 laps:
   - **Hazard Severity**:
     $$\text{Severity} = \begin{cases} \text{CRITICAL} & \text{if } \Delta_{\text{ahead}} < 1.5\text{s} \\ \text{MODERATE} & \text{if } 1.5\text{s} \le \Delta_{\text{ahead}} < 2.8\text{s} \end{cases}$$
   - **Projected Undercut Advantage**:
     $$\text{Advantage}_{\text{gain}} = \max\left(0, 2.1\text{s} - 0.3 \cdot \Delta_{\text{ahead}}\right)$$

---

## 4. Head-to-Head Telemetry Trace HUD

The Mission Control HUD provides synchronized telemetry comparison between two arbitrary drivers on the current lap:
- **Spatial Alignment**: Normalized across track distance $x \in [0, 5412\text{m}]$.
- **Channels**: Speed ($v$), Throttle percentage ($\theta$), and Braking pressure ($\beta$).
- **Differential Channel**:
  $$\Delta v(x) = v_{\text{driver}_1}(x) - v_{\text{driver}_2}(x)$$
  Identifies corner entry apex speeds, straight-line top speed deltas, and early throttle application zones.

---

## 5. Deterministic Replay Clock & Provenance Enforcement

To support testing, historical scenario review, and pre-race briefings:
1. **Replay Step Clock**: Enables stepping forward (+1 lap), seeking to an arbitrary lap, or continuous live synchronization (polling auto-tick every 2.5s).
2. **Provenance Metadata**: The UI strictly displays the `SIMULATION REPLAY` badge during step-clock playback and `LIVE CANONICAL` during real-time provider ingest, preventing any false attribution of simulated ticks to authoritative historical race results.

---

## 6. API Interface Contracts

| Method | Endpoint | Query Parameters | Description |
|---|---|---|---|
| `GET` | `/api/v1/live/sessions/{session_id}/state` | `lap: Optional[int]` | Retrieves session metadata, track status, weather, and elapsed time. |
| `GET` | `/api/v1/live/sessions/{session_id}/timing-tower` | `lap: Optional[int]` | Compiles full timing tower with positions, gaps, intervals, sector status, and tyre metrics. |
| `GET` | `/api/v1/live/sessions/{session_id}/race-control` | `lap: Optional[int]` | Retrieves active race control incidents and flags up to the current lap. |
| `GET` | `/api/v1/live/sessions/{session_id}/pit-alerts` | `lap: Optional[int]` | Evaluates pit window status and undercut threat radar for lead cars. |
| `GET` | `/api/v1/live/sessions/{session_id}/telemetry-comparison` | `driver_1, driver_2, lap` | Retrieves synchronized distance-aligned speed, throttle, and brake traces. |
| `POST` | `/api/v1/live/sessions/{session_id}/tick` | `step: int = 1` | Advances the replay clock by the specified lap count. |
| `POST` | `/api/v1/live/sessions/{session_id}/set-lap` | `lap: int` | Seeks the replay clock directly to a specified lap. |
| `POST` | `/api/v1/live/sessions/{session_id}/reset` | — | Resets the replay clock to Lap 1. |
