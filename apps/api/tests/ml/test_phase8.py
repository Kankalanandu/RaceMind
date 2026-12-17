"""
Phase 8 Tests — Feature Engineering, Model Registry, Predictive Inference, and XAI Attributions.
"""
import datetime

from sqlalchemy.orm import Session

from src.ml.features import FeatureExtractor
from src.ml.models import (
    ExplainableInferenceEngine,
    FinishingPositionPredictor,
    PodiumProbabilityClassifier,
    TyreDegradationEstimator,
)
from src.ml.service import MLService
from src.models.core import Circuit, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.ml import Prediction
from src.models.telemetry import Lap, Stint, TelemetryRecord


def _seed_ml_data(db_session: Session):
    """Seed comprehensive test environment for ML feature extraction and inference."""
    season = Season(year=2024, source="test", source_id="2024")
    db_session.add(season)
    db_session.flush()

    circuit = Circuit(name="Silverstone", source="test", source_id="SIL")
    db_session.add(circuit)
    db_session.flush()

    race = Race(
        season_id=season.id,
        circuit_id=circuit.id,
        name="British GP",
        round_number=12,
        date=datetime.date(2024, 7, 7),
        source="test",
        source_id="R12",
    )
    db_session.add(race)
    db_session.flush()

    session = RaceSession(race_id=race.id, name="Race", source="test", source_id="S12")
    db_session.add(session)
    db_session.flush()

    driver1 = Driver(code="VER", first_name="Max", last_name="Verstappen", source="test", source_id="1")
    driver2 = Driver(code="NOR", first_name="Lando", last_name="Norris", source="test", source_id="4")
    db_session.add_all([driver1, driver2])
    db_session.flush()

    # Add laps for driver1 (VER: fast & consistent ~88.5s)
    for i in range(1, 15):
        db_session.add(Lap(
            session_id=session.id,
            driver_id=driver1.id,
            lap_number=i,
            lap_duration=88.5 + (i * 0.04),
            sector_1_duration=28.1,
            sector_2_duration=32.2,
            sector_3_duration=28.2 + (i * 0.04),
            source="test",
            source_id=f"VER_L{i}",
        ))

    # Add laps for driver2 (NOR: slightly slower ~89.8s)
    for i in range(1, 15):
        db_session.add(Lap(
            session_id=session.id,
            driver_id=driver2.id,
            lap_number=i,
            lap_duration=89.8 + (i * 0.08),
            sector_1_duration=28.6,
            sector_2_duration=32.7,
            sector_3_duration=28.5 + (i * 0.08),
            source="test",
            source_id=f"NOR_L{i}",
        ))

    # Add Stints
    db_session.add(Stint(
        session_id=session.id,
        driver_id=driver1.id,
        stint_number=1,
        compound="MEDIUM",
        lap_start=1,
        lap_end=18,
        tyre_age_at_start=0,
        source="test",
        source_id="VER_ST1",
    ))
    db_session.add(Stint(
        session_id=session.id,
        driver_id=driver2.id,
        stint_number=1,
        compound="SOFT",
        lap_start=1,
        lap_end=15,
        tyre_age_at_start=0,
        source="test",
        source_id="NOR_ST1",
    ))

    # Add Telemetry for VER
    base_ts = datetime.datetime(2024, 7, 7, 14, 0, 0, tzinfo=datetime.timezone.utc)
    for i in range(50):
        db_session.add(TelemetryRecord(
            session_id=session.id,
            driver_id=driver1.id,
            timestamp=base_ts + datetime.timedelta(milliseconds=i * 200),
            speed=310 + i,
            throttle=85,
            brake=1 if i % 8 == 0 else 0,
            rpm=11500,
            gear=7,
            drs=0,
            source="test",
        ))

    db_session.commit()
    return season, circuit, race, session, driver1, driver2


# ---- 1. FEATURE EXTRACTION TESTS ----

def test_feature_extractor_with_data(db_session):
    _, _, _, session, driver1, _ = _seed_ml_data(db_session)
    extractor = FeatureExtractor(db_session)
    features = extractor.extract_driver_features(session.id, driver1.id)

    assert features["data_status"] == "AVAILABLE"
    assert features["valid_laps_count"] == 14
    assert features["mean_lap_time"] is not None
    assert features["fastest_lap_time"] is not None
    assert features["current_compound"] == "MEDIUM"
    assert features["max_speed"] >= 310
    assert features["telemetry_imputed"] is False


def test_feature_extractor_missing_telemetry(db_session):
    """Missing telemetry should trigger fallback imputation with diagnostic flag."""
    _, _, _, session, _, driver2 = _seed_ml_data(db_session)
    extractor = FeatureExtractor(db_session)
    features = extractor.extract_driver_features(session.id, driver2.id)

    assert features["telemetry_imputed"] is True
    assert features["max_speed"] == 325.0
    assert features["avg_throttle"] > 60.0


def test_feature_extractor_empty_session(db_session):
    season = Season(year=2024, source="test", source_id="2024E")
    circuit = Circuit(name="Spa", source="test", source_id="SPA")
    db_session.add_all([season, circuit])
    db_session.flush()

    race = Race(season_id=season.id, circuit_id=circuit.id, name="Belgian GP", round_number=14, date=datetime.date(2024, 7, 28), source="test", source_id="R14")
    db_session.add(race)
    db_session.flush()

    session = RaceSession(race_id=race.id, name="Race", source="test", source_id="S14")
    driver = Driver(code="LEC", first_name="Charles", last_name="Leclerc", source="test", source_id="16")
    db_session.add_all([session, driver])
    db_session.commit()

    extractor = FeatureExtractor(db_session)
    features = extractor.extract_driver_features(session.id, driver.id)

    assert features["data_status"] == "PARTIAL"
    assert features["valid_laps_count"] == 0
    assert features["mean_lap_time"] is None


# ---- 2. ML MODELS & XAI TESTS ----

def test_finishing_position_predictor_bounds():
    predictor = FinishingPositionPredictor()
    
    # Fast driver
    fast_features = {
        "mean_lap_time": 88.0,
        "season_avg_finish": 1.5,
        "degradation_rate_sec_per_lap": 0.02,
        "current_tyre_age": 5,
        "valid_laps_count": 20,
        "lap_consistency_std": 0.3,
    }
    pos_fast, conf_fast = predictor.predict(fast_features, baseline_pace=90.0)
    assert 1 <= pos_fast <= 3
    assert conf_fast >= 0.8

    # Slower driver
    slow_features = {
        "mean_lap_time": 93.0,
        "season_avg_finish": 16.0,
        "degradation_rate_sec_per_lap": 0.12,
        "current_tyre_age": 35,
        "valid_laps_count": 5,
        "lap_consistency_std": 2.2,
    }
    pos_slow, conf_slow = predictor.predict(slow_features, baseline_pace=90.0)
    assert 12 <= pos_slow <= 20
    assert conf_slow < conf_fast


def test_podium_probability_classifier():
    classifier = PodiumProbabilityClassifier()
    features = {"degradation_rate_sec_per_lap": 0.03}
    
    prob_p1 = classifier.predict_proba(1, features)
    prob_p3 = classifier.predict_proba(3, features)
    prob_p10 = classifier.predict_proba(10, features)

    assert prob_p1 > prob_p3 > prob_p10
    assert 0.7 <= prob_p1 <= 0.99
    assert prob_p10 <= 0.05


def test_tyre_degradation_cliff_estimator():
    estimator = TyreDegradationEstimator()
    f1_config = {"tyre_cliff_laps": {"SOFT": 18, "MEDIUM": 28, "HARD": 42}}

    soft_features = {"current_compound": "SOFT", "laps_completed": 10, "current_tyre_age": 10, "degradation_rate_sec_per_lap": 0.08}
    hard_features = {"current_compound": "HARD", "laps_completed": 10, "current_tyre_age": 10, "degradation_rate_sec_per_lap": 0.03}

    # Without championship tyre configuration, estimator returns -1 (INSUFFICIENT DATA)
    assert estimator.estimate_cliff_lap(soft_features) == -1

    cliff_soft = estimator.estimate_cliff_lap(soft_features, championship_config=f1_config)
    cliff_hard = estimator.estimate_cliff_lap(hard_features, championship_config=f1_config)

    assert cliff_soft < cliff_hard


def test_explainable_inference_attributions():
    features = {
        "mean_lap_time": 88.5,
        "season_avg_finish": 2.0,
        "degradation_rate_sec_per_lap": 0.025,
        "max_speed": 338.0,
    }
    attributions = ExplainableInferenceEngine.calculate_attributions(features, baseline_pace=90.0)
    
    assert len(attributions) >= 3
    features_present = [a["feature"] for a in attributions]
    assert "Lap Pace Advantage" in features_present
    assert "Season Historical Form" in features_present
    assert all("impact" in a and "direction" in a for a in attributions)


# ---- 3. MODEL REGISTRY & ML SERVICE TESTS ----

def test_model_registry_seeding_and_list(db_session):
    service = MLService(db_session)
    models = service.list_models()

    assert len(models) >= 3
    names = [m.name for m in models]
    assert "finishing_position_predictor" in names
    assert "podium_probability_classifier" in names
    assert "tyre_degradation_estimator" in names
    assert all(m.is_active for m in models)


def test_generate_session_predictions(db_session):
    _, _, _, session, driver1, driver2 = _seed_ml_data(db_session)
    service = MLService(db_session)

    summary = service.generate_session_predictions(session.id)

    assert summary.session_id == session.id
    assert len(summary.predictions) == 2
    assert summary.disclaimer is not None

    # VER should be predicted ahead of NOR due to faster pace
    p_ver = next(p for p in summary.predictions if p.driver_id == driver1.id)
    p_nor = next(p for p in summary.predictions if p.driver_id == driver2.id)

    assert p_ver.predicted_position < p_nor.predicted_position
    assert p_ver.podium_probability > p_nor.podium_probability
    assert len(p_ver.key_factors) > 0

    # Verify predictions are stored in DB
    stored_preds = db_session.query(Prediction).filter(Prediction.session_id == session.id).all()
    assert len(stored_preds) >= 6  # 3 targets * 2 drivers


# ---- 4. REST API ENDPOINTS TESTS ----

def test_api_models_endpoints(client):
    response = client.get("/api/v1/models")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 3
    assert "version" in data[0]

    model_id = data[0]["id"]
    detail_res = client.get(f"/api/v1/models/{model_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["name"] == data[0]["name"]


def test_api_predictions_endpoints(client, db_session):
    _, _, _, session, driver1, _ = _seed_ml_data(db_session)

    # Generate predictions
    gen_res = client.post(f"/api/v1/predictions/sessions/{session.id}/generate")
    assert gen_res.status_code == 200
    gen_data = gen_res.json()
    assert len(gen_data["predictions"]) == 2

    # Query predictions
    get_res = client.get(f"/api/v1/predictions/sessions/{session.id}")
    assert get_res.status_code == 200
    get_data = get_res.json()
    assert len(get_data["predictions"]) == 2
    assert get_data["predictions"][0]["driver_code"] == "VER"

    # Query features
    feat_res = client.get(f"/api/v1/predictions/sessions/{session.id}/drivers/{driver1.id}/features")
    assert feat_res.status_code == 200
    feat_data = feat_res.json()
    assert feat_data["features"]["mean_lap_time"] is not None

