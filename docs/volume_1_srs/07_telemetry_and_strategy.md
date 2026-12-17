# RACEMIND SRS — CHAPTER 07: TELEMETRY & STRATEGY INTELLIGENCE

## 1. Overview & Core Philosophy

RaceMind Phase 7 establishes the canonical domain models, ingestion pipelines, storage strategies, APIs, and user interfaces for high-frequency motorsport telemetry and observed race strategy.

### Critical Semantic Rule
```text
OBSERVED EVENT ≠ DERIVED ANALYTICS ≠ PREDICTION ≠ SIMULATION
```
- **Observed Events**: Laps completed, sector timings recorded, pit stops taken, tyre stints executed, and race control flags/directives dispatched.
- **Derived Analytics**: Max/average speed traces, brake sample aggregations, throttle application metrics, and gear usage distributions.
- **Predictions & Simulations**: Strictly deferred to Phase 8 and Phase 9. No predictive models or counterfactual strategy simulations are executed in Phase 7.

---

## 2. Canonical Domain Models

The domain models reside in `apps/api/src/models/telemetry.py` and are registered in Alembic revision `63d2d74ccab2`.

### 2.1 Lap (`laps`)
Represents single lap observations.
- Primary Key: `id` (Integer)
- Foreign Keys: `session_id -> sessions.id`, `driver_id -> drivers.id`
- Metrics:
  - `lap_number` (Integer, non-null)
  - `lap_duration` (Float, seconds)
  - `sector_1_duration`, `sector_2_duration`, `sector_3_duration` (Float, seconds)
  - `is_pit_out_lap` (Boolean)
- Constraints: `uq_lap_session_driver_lapnum` (`session_id`, `driver_id`, `lap_number`)
- Indexes: `session_id`, `driver_id`, `source`, `source_id`

### 2.2 Stint (`stints`)
Represents tyre stint observations.
- Primary Key: `id` (Integer)
- Foreign Keys: `session_id -> sessions.id`, `driver_id -> drivers.id`
- Metrics:
  - `stint_number` (Integer, non-null)
  - `compound` (String: `SOFT`, `MEDIUM`, `HARD`, `INTERMEDIATE`, `WET`, or `UNKNOWN`)
  - `lap_start` (Integer, non-null)
  - `lap_end` (Integer, non-null)
  - `tyre_age_at_start` (Integer)
- Constraints: `uq_stint_session_driver_stintnum` (`session_id`, `driver_id`, `stint_number`)

### 2.3 PitStop (`pit_stops`)
Represents observed pit stop durations.
- Primary Key: `id` (Integer)
- Foreign Keys: `session_id -> sessions.id`, `driver_id -> drivers.id`
- Metrics:
  - `lap_number` (Integer, non-null)
  - `pit_duration` (Float, seconds in stationary box)
  - `lane_duration` (Float, seconds total pit lane transit)
- Constraints: `uq_pitstop_session_driver_lapnum` (`session_id`, `driver_id`, `lap_number`)

### 2.4 TelemetryRecord (`telemetry`)
High-frequency channel readings. To maximize ingestion throughput and minimize disk footprint, row-level `created_at`/`updated_at` overhead is omitted in favor of the hardware telemetry `timestamp`.
- Primary Key: `id` (Integer)
- Foreign Keys: `session_id -> sessions.id`, `driver_id -> drivers.id`
- Channels:
  - `timestamp` (DateTime with timezone)
  - `speed` (Integer, km/h)
  - `throttle` (Integer, 0-100%)
  - `brake` (Integer, 0 or 100% / analog)
  - `rpm` (Integer)
  - `gear` (Integer, 1-8)
  - `drs` (Integer/Enum channel state)
- Constraints & Indexes:
  - `uq_telemetry_session_driver_time` (`session_id`, `driver_id`, `timestamp`)
  - Composite B-Tree Index: `idx_telemetry_session_driver_time` (`session_id`, `driver_id`, `timestamp`)

### 2.5 RaceControlEvent (`race_control`)
Session-wide official race direction directives.
- Primary Key: `id` (Integer)
- Foreign Keys: `session_id -> sessions.id`
- Metrics:
  - `timestamp` (DateTime with timezone)
  - `category` (String, e.g., "Flag", "SafetyCar", "Drs")
  - `message` (String)
  - `lap_number` (Integer, optional)
- Constraints: `uq_racecontrol_event` (`session_id`, `timestamp`, `category`, `message`)

---

## 3. Storage Strategy & Uncontrolled Download Protection

1. **Avoidance of EAV (Entity-Attribute-Value)**: EAV tables incur severe indexing and join penalties for multi-channel time-series queries. Telemetry records utilize columnar-aligned typed columns.
2. **Chunking / Driver Scoping**: Telemetry ingestion is partitioned per driver to prevent memory exhaustion when fetching from external providers.
3. **Query Guardrails**: All telemetry car-data endpoints require `session_id` and `driver_id` path scoping, with an enforced default limit (e.g. `limit=5000`) to prevent unconstrained dataset dumps.

---

## 4. Ingestion & Provider Mapping

- **Provider**: OpenF1 API (`https://api.openf1.org/v1`)
  - `/laps` -> Canonical `Lap`
  - `/stints` -> Canonical `Stint`
  - `/pit` -> Canonical `PitStop`
  - `/car_data` -> Canonical `TelemetryRecord`
  - `/race_control` -> Canonical `RaceControlEvent`
- **Identifier Decoupling**: OpenF1 `driver_number` and `session_key` are resolved against canonical `Driver.source_id` and `Session.source_id` lookup tables before foreign keys are assigned.
- **Idempotency & Deduplication**:
  - Laps, Stints, Pit Stops, and Race Control records utilize natural multi-column unique constraints with upsert logic.
  - Telemetry ingestion performs atomic driver-session replacement to guarantee clean repeated ingestion.

---

## 5. Strategy Event Model & Timeline

The `StrategyService` (`apps/api/src/strategy/service.py`) dynamically aggregates observed domain events into a unified chronological sequence:
- `STINT_START`: Observed compound, start/end lap boundaries, initial tyre age.
- `PIT_STOP`: Observed in-lap, stationary duration, lane transit duration.
- `RACE_CONTROL`: Track status flags (Yellow, Green, Red), Safety Car (SC), Virtual Safety Car (VSC).

Timeline events are sorted primarily by `lap_number` and secondarily by event priority (`RACE_CONTROL` -> `PIT_STOP` -> `STINT_START`).

---

## 6. Telemetry Analytics Service

Database-side aggregation is executed via SQLAlchemy expressions:
- `max_speed`: `func.max(TelemetryRecord.speed)`
- `avg_speed`: `func.avg(TelemetryRecord.speed)`
- `avg_throttle`: `func.avg(TelemetryRecord.throttle)`
- `brake_events`: `func.count(TelemetryRecord.id).filter(TelemetryRecord.brake > 0)`
- `gear_distribution`: `SELECT gear, count(id) GROUP BY gear`

---

## 7. Frontend Integration

1. **Telemetry Workspace (`apps/web/src/pages/Telemetry.tsx`)**:
   - Session & Driver Selectors
   - Multi-channel selector (Speed, Throttle, Brake, RPM, Gear, DRS)
   - Sparkline SVG trace rendering
   - Lap breakdown table with Sector 1/2/3 timing and Pit-Out flags
   - Driver comparison mode (Driver A vs Driver B)
2. **Strategy Workspace (`apps/web/src/pages/Strategy.tsx`)**:
   - Stint compound visualization (color-coded tyre badges: Soft, Medium, Hard, Inter, Wet)
   - Pit stop breakdown table
   - Chronological observed strategy timeline with event icons

---

## 8. Limitations & Future Work

1. **Distance-Based Synchronization**: Telemetry synchronization between drivers currently relies on timestamp alignment. Precise micro-sector distance interpolation is planned for advanced analytics in subsequent phases.
2. **Downsampling / Windowing**: For complete race stints spanning over 100,000 telemetry points, server-side LTTB (Largest-Triangle-Three-Buckets) downsampling will be introduced to maintain 60fps client chart rendering.
