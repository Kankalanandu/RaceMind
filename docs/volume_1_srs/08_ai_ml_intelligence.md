# RACEMIND SRS — CHAPTER 08: AI / ML INTELLIGENCE & FEATURE ENGINEERING

## 1. Executive Summary & Philosophy

RaceMind Phase 8 establishes the machine learning, feature engineering, model registry, inference pipeline, and Explainable AI (XAI) capabilities of the platform.

### Core Architectural Separation
```text
OBSERVED EVENT ≠ DERIVED ANALYTICS ≠ PREDICTION ≠ SIMULATION
```
- **Observed Events**: Canonical race results, lap times, sector splits, pit stops, and telemetry records.
- **Derived Analytics**: Historical averages, pace differentials, and telemetry aggregations.
- **Predictions (Phase 8)**: Statistical and algorithmic projections estimating future or unobserved outcomes (e.g., race finish order, podium probabilities, tyre cliff boundaries). Every prediction carries confidence scores, model provenance, and XAI feature attributions.
- **Simulations (Phase 9)**: Counterfactual "what-if" scenario modeling and strategy branches.

---

## 2. Canonical Domain Models

The database models are declared in `apps/api/src/models/ml.py` and managed via Alembic revision `5b86d8fada7a`.

### 2.1 Model Registry (`ml_models`)
Tracks validated models deployed in production:
- Primary Key: `id` (Integer)
- `name`: Model identifier (e.g., `finishing_position_predictor`)
- `version`: Semantic version string (e.g., `v1.0.0`)
- `model_type`: Objective type (`REGRESSION`, `CLASSIFICATION`)
- `target_variable`: Projected target (e.g., `finishing_position`, `podium_probability`, `tyre_cliff_lap`)
- `hyperparameters`: Model hyperparameter dictionary (JSON)
- `metrics`: Offline validation benchmarks (JSON, e.g., `{"mae": 1.42, "rmse": 1.89, "r2_score": 0.81}`)
- `is_active`: Boolean flag indicating whether the model participates in inference
- Constraint: Unique on `(name, version)`

### 2.2 Feature Store (`feature_sets`)
Persists feature snapshots for historical traceability and model reproducibility:
- Primary Key: `id` (Integer)
- Foreign Keys: `session_id -> sessions.id`, `driver_id -> drivers.id`
- `features`: Dictionary of normalized numerical and categorical features (JSON)
- `feature_count`: Total feature count
- Constraint: Unique on `(session_id, driver_id)`

### 2.3 Predictions (`predictions`)
Stores inference results generated across race sessions:
- Primary Key: `id` (Integer)
- Foreign Keys: `model_id -> ml_models.id`, `session_id -> sessions.id`, `driver_id -> drivers.id`
- `target`: Prediction objective identifier
- `predicted_value`: Numerical outcome
- `confidence`: Confidence score bounded in $[0.0, 1.0]$
- `explanation`: Ranked array of feature impacts (`feature`, `impact`, `direction`, `description`)
- `input_features`: Snapshot of feature vector fed to model
- Constraint: Unique on `(model_id, session_id, driver_id, target)`

---

## 3. Feature Engineering Engine (`FeatureExtractor`)

Implemented in `apps/api/src/ml/features.py`, conforming to `ml-best-practices`:

1. **Lap Pace & Consistency**:
   - `mean_lap_time`: Average of clean, non-pit out laps
   - `fastest_lap_time`: Single lap peak performance
   - `lap_consistency_std`: Variance / standard deviation across clean laps
2. **Sector Micro-Dynamics**:
   - `mean_sector_1`, `mean_sector_2`, `mean_sector_3` timings
3. **Tyre Stint Dynamics**:
   - `current_stint_number`, `current_compound` (Soft, Medium, Hard, etc.)
   - `current_tyre_age`: Calculated from lap start and session progress
   - `degradation_rate_sec_per_lap`: Measured pace decay rate across current stint
4. **Vehicle Dynamics from Telemetry**:
   - `max_speed`, `avg_throttle`, `brake_sample_ratio`
   - Strict fallback imputation with `telemetry_imputed: True` diagnostic flag when hardware streams are missing
5. **Historical Season Context**:
   - `season_avg_finish`: Driver's championship finishing average
   - `season_total_points`: Cumulative driver championship points

---

## 4. Predictive Models & Explainable AI (XAI)

Implemented in `apps/api/src/ml/models.py`:

### 4.1 Finishing Position Predictor
- Hybrid regression model estimating expected finish position ($P \in [1, 20]$).
- Weights historical season form, clean-air lap pace delta relative to session baseline, tyre degradation rates, and stint age.
- Generates confidence score reflecting sample size and lap consistency.

### 4.2 Podium Probability Classifier
- Calibrated logistic model computing $P(\text{Finish} \le 3)$:
  $$P(\text{Podium}) = \frac{1}{1 + e^{(\text{Predicted Pos} - 3.5) \cdot 0.85}}$$
- Adjusted for high tyre wear penalty when degradation exceeds threshold.

### 4.3 Tyre Degradation & Cliff Lap Estimator
- Compound-specific degradation model estimating remaining tyre lifespan and projecting exact lap where thermal dropoff occurs.

### 4.4 Explainable Inference Engine (XAI)
- Computes transparent feature attributions for every prediction, identifying positive contributors (e.g. `Lap Pace Advantage: +0.42s`, `Season Historical Form: +0.80s`) and negative drag factors (e.g. `High Tyre Degradation: -0.95s`).

---

## 5. API Layer

Exposed under `/api/v1` and registered in `apps/api/src/api/v1/api.py`:

- `GET /api/v1/models`: List all registered models with validation metrics and active state.
- `GET /api/v1/models/{model_id}`: Retrieve detailed hyperparameters and schema for a specific model.
- `GET /api/v1/predictions/sessions/{session_id}`: Return race outcome predictions for all participating drivers.
- `POST /api/v1/predictions/sessions/{session_id}/generate`: Trigger on-demand inference run.
- `GET /api/v1/predictions/sessions/{session_id}/drivers/{driver_id}/features`: Retrieve engineered feature set.

---

## 6. Frontend Dashboards

1. **Predictions Workspace (`apps/web/src/pages/Predictions.tsx`)**:
   - Session selector and "Run Inference" trigger.
   - Predicted Finishing Grid table with podium probability chips and confidence progress meters.
   - Interactive driver drilldown pane displaying Explainable AI (XAI) feature attribution breakdown.
   - Prominent semantic disclaimer badge:
     `PREDICTION (AI/ML) — Statistical model estimation. Not an observed race result.`
2. **AI Insights & Model Registry (`apps/web/src/pages/AIInsights.tsx`)**:
   - Strategic AI alerts (Undercut threat window, thermal degradation cliff, pace consistency anomalies).
   - Production Model Registry table displaying active models, versions, targets, and evaluation metrics.
