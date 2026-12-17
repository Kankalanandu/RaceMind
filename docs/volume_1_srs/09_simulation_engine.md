# RACEMIND SRS — CHAPTER 09: SIMULATION ENGINE & COUNTERFACTUAL STRATEGY SCENARIOS

## 1. Executive Summary & Semantic Principles

RaceMind Phase 9 implements the **Simulation Engine & Counterfactual Strategy Sandbox**. It provides the engineering capabilities to explore synthetic "what-if" strategic permutations against authoritative baseline data.

### Core Architectural Separation
```text
OBSERVED EVENT ≠ DERIVED ANALYTICS ≠ PREDICTION ≠ SIMULATION
```
- **Observed Events**: Authoritative records of what occurred in reality (e.g., driver pitted on Lap 24 for Hard tyres).
- **Derived Analytics**: Mathematical summarization of observed data (e.g., average stint pace, reliability counts).
- **Predictions**: Statistical inferences estimating expected outcomes under default conditions.
- **Simulations (Phase 9)**: Counterfactual, synthetic "what-if" evaluations exploring alternate decisions (e.g. pitting 5 laps earlier, pitting under an unexpected Virtual Safety Car, or running an aggressive 2-stop sprint).

> **Architectural Invariant**: Simulations **never** modify or overwrite actual race records, telemetry streams, or predictive models. All simulation data is cleanly segregated into `simulation_scenarios` and `simulation_results`.

---

## 2. Mathematical & Physical Modeling

The simulation engine (`apps/api/src/simulation/engine.py`) models lap-by-lap race progression deterministically:

$$T_{\text{lap}} = T_{\text{base}} + \Delta_{\text{compound}} + \Delta_{\text{deg}}(a) - (\beta_{\text{fuel}} \cdot n) + \Delta_{\text{pit}} + \Delta_{\text{traffic}}$$

Where:
- $T_{\text{base}}$: Driver clean air base pace (derived from non-pit out laps in canonical data)
- $\Delta_{\text{compound}}$: Compound speed offset relative to Medium:
  - $\text{Soft}: -0.65\text{s}$
  - $\text{Medium}: 0.00\text{s}$
  - $\text{Hard}: +0.60\text{s}$
  - $\text{Intermediate}: +3.50\text{s}$
  - $\text{Wet}: +8.00\text{s}$
- $\Delta_{\text{deg}}(a)$: Non-linear tyre wear function of tyre age $a$:
  - Linear wear below cliff: $\Delta_{\text{deg}}(a) = r_{\text{deg}} \cdot a$
  - Exponential thermal cliff beyond threshold $a_{\text{cliff}}$:
    $$\Delta_{\text{deg}}(a) = (r_{\text{deg}} \cdot a_{\text{cliff}}) + 2.5 \cdot r_{\text{deg}} \cdot (a - a_{\text{cliff}}) + 0.12 \cdot (a - a_{\text{cliff}})^{1.3}$$
- $\beta_{\text{fuel}}$: Fuel mass burn-off advantage ($\approx -0.035\text{s}/\text{lap}$)
- $\Delta_{\text{pit}}$: Pit lane transit loss:
  - Green flag pit stop: $+21.5\text{s}$
  - Virtual Safety Car (VSC) pit stop: $+12.0\text{s}$ (cheap pit stop dynamic)
  - Full Safety Car (SC) pit stop: $+10.5\text{s}$
- $\Delta_{\text{traffic}}$: Dirty-air wake drag penalty when trapped behind competitors ($+0.55\text{s}/\text{lap}$)

---

## 3. Canonical Domain Models

Managed via Alembic migration `a77a42cbed86`:

### 3.1 SimulationScenario (`simulation_scenarios`)
- `id`: Integer primary key
- `name`: Scenario title (e.g., "Max Verstappen 2-Stop Undercut on Lap 16")
- `description`: Detailed tactical hypothesis
- `session_id`: ForeignKey to `sessions.id`
- `driver_id`: ForeignKey to `drivers.id`
- `base_strategy`: JSON specification of baseline stints (`stint_number`, `compound`, `lap_start`, `lap_end`)
- `counterfactual_strategy`: JSON specification of hypothetical strategy
- `parameters`: JSON configuration (`pit_lane_loss_green`, `pit_lane_loss_vsc`, `vsc_sc_laps`, `fuel_burn_per_lap`)

### 3.2 SimulationResult (`simulation_results`)
- `id`: Integer primary key
- `scenario_id`: ForeignKey to `simulation_scenarios.id`
- `simulated_total_time`: Cumulative counterfactual race duration (seconds)
- `delta_to_baseline`: Net race delta ($\Delta T < 0 \implies$ counterfactual strategy is faster)
- `simulated_finish_position`: Estimated counterfactual finish position
- `position_delta`: Change in position ($\Delta P > 0 \implies$ positions gained)
- `outcome_verdict`: Categorical classification (`FASTER_UNDERCUT`, `FASTER_VSC_OPPORTUNITY`, `FASTER_TIRE_ADVANTAGE`, `SLOWER_DEGRADATION_CLIFF`, `NEUTRAL`)
- `lap_by_lap_projection`: Complete lap-by-lap comparison array
- `summary`: Narrative tactical explanation

---

## 4. REST API Endpoints

Exposed under `/api/v1/simulations`:

- `POST /api/v1/simulations/scenarios`: Create and configure a counterfactual scenario.
- `GET /api/v1/simulations/scenarios/{scenario_id}`: Retrieve scenario specification.
- `POST /api/v1/simulations/scenarios/{scenario_id}/run`: Run simulation engine and persist results.
- `GET /api/v1/simulations/scenarios/{scenario_id}/results`: Retrieve result projection and delta curves.
- `GET /api/v1/simulations/sessions/{session_id}/drivers/{driver_id}/presets`: List pre-configured tactical templates.

---

## 5. Tactical Presets Available

1. **Aggressive 5-Lap Undercut**: Pits 5 laps before baseline onto fresh compound, leveraging clean air out-lap delta.
2. **Virtual Safety Car Discount Pit (Lap 22)**: Exploits sudden neutralization saving $\approx 9.5\text{s}$ lane transit loss.
3. **Aggressive 2-Stop Sprint**: Splits race into 3 high-pace stints (Medium-Hard-Soft), attacking cars suffering high wear on 1-stop strategies.

---

## 6. Frontend Simulation Sandbox

Implemented in `apps/web/src/pages/Simulation.tsx`:
- Quick-select template presets
- Interactive stint editor (compound, pit lap, stint boundaries)
- Real-time SVG cumulative time delta curve
- Side-by-side stint comparison timeline
- Executive tactical verdict cards with semantic disclaimers
