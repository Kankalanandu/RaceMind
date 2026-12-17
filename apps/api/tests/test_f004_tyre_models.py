from src.ml.models import TyreDegradationEstimator


def test_tyre_estimator_championship_agnostic():
    estimator = TyreDegradationEstimator()
    features = {
        "current_compound": "PRIME",
        "laps_completed": 10,
        "current_tyre_age": 5,
        "degradation_rate_sec_per_lap": 0.05
    }
    
    # Should return -1 (Insufficient data) if no config
    assert estimator.estimate_cliff_lap(features) == -1
    
    # Should return -1 if config missing the compound
    config = {"tyre_cliff_laps": {"OPTION": 20}}
    assert estimator.estimate_cliff_lap(features, config) == -1
    
    # Should calculate properly if compound exists in config
    config = {"tyre_cliff_laps": {"PRIME": 40}}
    cliff_lap = estimator.estimate_cliff_lap(features, config)
    # Stint lap start = max(1, 10 - 5) = 5
    # wear_factor = 0.05 / 0.05 = 1.0
    # lifespan = 40
    # cliff = 5 + 40 = 45
    assert cliff_lap == 45
