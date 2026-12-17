# RaceMind Phase 6: Motorsport Analytics Engine

## 1. Analytics Architecture

The Analytics Engine transforms observed motorsport facts into deterministic, reproducible metrics.
Crucially, **analytics never modify authoritative `RaceResult` or `RaceSession` data.**

### 1.1 Core Flow
1. **API Layer**: `/api/v1/analytics/*`
2. **Service Layer**: `AnalyticsService` in `src/analytics/service.py`
3. **Repository Layer**: Reads directly from canonical models using SQLAlchemy joins.
4. **Data Delivery**: Outputs adhere to the `AnalyticsMetric` contract schema.

## 2. API Contract

All metrics conform to the following semantic structure:
```json
{
  "metric": "average_finish",
  "value": 2.5,
  "unit": "position",
  "scope": {
    "season_id": 1,
    "driver_id": 1
  },
  "data_status": "AVAILABLE",
  "calculated_at": "2026-09-17T15:00:00Z"
}
```

### 2.1 Data Status ENUM
- `AVAILABLE`: Valid calculation successfully performed.
- `PARTIAL`: Calculation performed but some underlying data elements were missing.
- `INSUFFICIENT_DATA`: Calculation aborted due to mathematically insufficient inputs (e.g., trying to average 0 finishes).
- `UNAVAILABLE`: The data required for this metric has not yet been ingested into the platform.

## 3. Implemented Metrics (Phase 6)

### 3.1 Driver Season Performance
- **Total Points**
  - Definition: Sum of points awarded to the driver in a given season.
  - Calculation: `sum(RaceResult.points)` where `season_id` matches.
  - Missing Data Handling: Defaults to 0 if no results found.
- **Classified Finish (Average Finish)**
  - Definition: The mathematical average of finishing positions across all *classified* race results.
  - Calculation: `sum(valid_positions) / count(valid_positions)`.
  - Exclusion: This metric excludes records where `position` is `None` (representing non-classification, such as DNF, DNS, DSQ).
  - Note: This is a purely mathematical average of classified finishes. It does *not* represent overall performance in isolation, as it ignores non-finishes.
- **Non-Classified Result Count (Reliability)**
  - Definition: Total count of non-classified results for the driver.
  - Calculation: Count of `RaceResult` where `position IS NULL`.
  - Limitation: The underlying `status` strings from providers vary wildly (e.g., "Engine", "+1 Lap", "Collision"). Perfect classification between DNF, DNS, and DSQ requires a robust enum mapping. For Phase 6, this metric acts as a heuristic identifying all unclassified events combined, rather than an authoritative exact DNF count.

### 3.2 Constructor Season Performance
- **Total Points**
  - Definition: Sum of points awarded to all drivers operating for the constructor in a given season.
- **Average Finish**
  - Definition: The mathematical average of finishing positions for the constructor's cars.

## 4. Deferred Metrics

The following metrics are structurally defined in the frontend but currently return `UNAVAILABLE` because the underlying raw facts do not yet exist in the schema:

1. **Average Lap Pace** - Requires Phase 7 (`Telemetry` / `Laps`).
2. **Sector Performance** - Requires Phase 7 (`Telemetry` / `Sectors`).
3. **Tyre Degradation** - Requires Phase 7 (`Stints` / `Tyres`).
4. **Pit Stop Efficiency** - Requires Phase 7 (`PitStops`).
5. **Position Change** - Requires qualifying data / starting grid position, which are currently not mapped in `RaceResult`.
