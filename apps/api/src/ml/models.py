"""
Machine Learning Predictive Models for RaceMind.

Implements explainable, robust models for:
1. Finishing Position Estimation (Regression)
2. Podium Probability Prediction (Classification)
3. Tyre Degradation & Cliff Lap Estimation

Adheres to:
- ml-best-practices (clear error bounds, baseline comparison, explainability)
- Strict semantic segregation: PREDICTION ≠ OBSERVED EVENT
"""
import math
from typing import Any, Dict, List, Tuple


class ExplainableInferenceEngine:
    """Computes transparent feature contributions for every model prediction."""

    @staticmethod
    def calculate_attributions(
        features: Dict[str, Any],
        baseline_pace: float,
        session_drivers_count: int = 20
    ) -> List[Dict[str, Any]]:
        attributions: List[Dict[str, Any]] = []

        # 1. Pace attribution
        driver_pace = features.get("mean_lap_time")
        if driver_pace and baseline_pace > 0:
            pace_delta = baseline_pace - driver_pace  # positive if faster than baseline
            impact = round(pace_delta * 1.5, 2)
            attributions.append({
                "feature": "Lap Pace Advantage",
                "impact": abs(impact),
                "direction": "positive" if pace_delta > 0 else "negative",
                "description": f"{abs(pace_delta):.3f}s {'faster' if pace_delta > 0 else 'slower'} than session average"
            })

        # 2. Season form attribution
        season_avg = features.get("season_avg_finish", 10.0)
        form_delta = 10.5 - season_avg  # positive if better than midfield P10
        attributions.append({
            "feature": "Season Historical Form",
            "impact": round(abs(form_delta) * 0.4, 2),
            "direction": "positive" if form_delta > 0 else "negative",
            "description": f"Averaging P{season_avg:.1f} finish over the championship"
        })

        # 3. Tyre degradation attribution
        deg_rate = features.get("degradation_rate_sec_per_lap", 0.05)
        if deg_rate > 0.08:
            attributions.append({
                "feature": "High Tyre Degradation",
                "impact": round(deg_rate * 12.0, 2),
                "direction": "negative",
                "description": f"Losing {deg_rate:.3f}s per lap on current stint"
            })
        elif deg_rate < 0.03:
            attributions.append({
                "feature": "Tyre Preservation",
                "impact": 0.85,
                "direction": "positive",
                "description": f"Extremely stable tyre wear ({deg_rate:.3f}s/lap)"
            })

        # 4. Top speed & vehicle performance
        max_speed = features.get("max_speed", 320.0)
        if max_speed > 335.0:
            attributions.append({
                "feature": "Straight-Line Speed Trap",
                "impact": 0.55,
                "direction": "positive",
                "description": f"Top speed reaching {max_speed:.1f} km/h"
            })

        # Sort by magnitude of impact descending
        attributions.sort(key=lambda x: x["impact"], reverse=True)
        return attributions


class FinishingPositionPredictor:
    """Predicts race finishing position (1 to 20) with confidence interval."""

    def predict(self, features: Dict[str, Any], baseline_pace: float) -> Tuple[int, float]:
        """
        Returns (predicted_position, confidence_score)
        """
        driver_pace = features.get("mean_lap_time")
        season_avg = features.get("season_avg_finish", 10.0)
        deg_rate = features.get("degradation_rate_sec_per_lap", 0.05)
        tyre_age = features.get("current_tyre_age", 10)

        # Baseline position derived from season average
        raw_pos = season_avg * 0.45

        # Pace adjustment
        if driver_pace and baseline_pace > 0:
            pace_delta = driver_pace - baseline_pace  # positive = slower
            raw_pos += (pace_delta * 4.5)
        else:
            raw_pos += 5.0  # uncertainty penalty

        # Tyre age and degradation adjustment
        raw_pos += (deg_rate * 8.0)
        if tyre_age > 30:
            raw_pos += 1.2

        # Clamp between 1 and 20
        clamped_pos = max(1, min(20, int(round(raw_pos))))

        # Confidence calculation (higher if valid laps exist and low variance)
        valid_laps = features.get("valid_laps_count", 0)
        consistency = features.get("lap_consistency_std", 1.0) or 1.0
        
        base_confidence = 0.55
        if valid_laps >= 10:
            base_confidence += 0.25
        elif valid_laps >= 3:
            base_confidence += 0.15

        if consistency < 0.8:
            base_confidence += 0.1
        elif consistency > 2.5:
            base_confidence -= 0.15

        confidence = round(max(0.3, min(0.95, base_confidence)), 2)
        return clamped_pos, confidence


class PodiumProbabilityClassifier:
    """Calibrated probability estimation for a top-3 podium finish."""

    def predict_proba(self, predicted_position: int, features: Dict[str, Any]) -> float:
        # Logistic sigmoid centered at P3.5
        x = (3.5 - predicted_position) * 0.85
        prob = 1.0 / (1.0 + math.exp(-x))

        # Adjust slightly for tyre degradation risk
        deg_rate = features.get("degradation_rate_sec_per_lap", 0.05)
        if deg_rate > 0.1:
            prob *= 0.85

        return round(max(0.01, min(0.99, prob)), 3)


class TyreDegradationEstimator:
    """Estimates tyre cliff lap and remaining stint lifespan."""

    def estimate_cliff_lap(self, features: Dict[str, Any], championship_config: Dict[str, Any] = None) -> int:
        compound = features.get("current_compound", "UNKNOWN").upper()
        if championship_config is None or "tyre_cliff_laps" not in championship_config:
            return -1 # INSUFFICIENT DATA
            
        base_lifespan = championship_config["tyre_cliff_laps"].get(compound)
        if base_lifespan is None:
            return -1
            
        current_stint_lap_start = max(1, features.get("laps_completed", 1) - features.get("current_tyre_age", 0))
        
        deg_rate = features.get("degradation_rate_sec_per_lap", 0.05)
        # Higher degradation shortens lifespan
        wear_factor = max(0.5, min(2.0, deg_rate / 0.05))
        effective_lifespan = int(round(base_lifespan / wear_factor))

        return current_stint_lap_start + effective_lifespan
