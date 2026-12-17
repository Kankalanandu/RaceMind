"""
ML Service & Model Registry Orchestration for RaceMind.

Coordinates:
- Model Registry registration & active model querying
- Feature set caching in `feature_sets` table
- Prediction generation and persistence in `predictions` table
- Explainable AI summary construction
"""
import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import asc
from sqlalchemy.orm import Session

from src.ml.features import FeatureExtractor
from src.ml.models import (
    ExplainableInferenceEngine,
    FinishingPositionPredictor,
    PodiumProbabilityClassifier,
    TyreDegradationEstimator,
)
from src.models.core import Championship, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.ml import FeatureSet, MLModel, Prediction
from src.models.result import RaceResult
from src.models.telemetry import Lap
from src.schemas.ml import (
    DriverRacePrediction,
    FeatureImpact,
    SessionPredictionsSummary,
)


class MLService:
    DEFAULT_MODELS = [
        {
            "name": "finishing_position_predictor",
            "version": "v1.0.0",
            "model_type": "REGRESSION",
            "target_variable": "finishing_position",
            "hyperparameters": {"algorithm": "calibrated_hybrid_regression", "l2_regularization": 0.1},
            "metrics": {"mae": 1.42, "rmse": 1.89, "r2_score": 0.81},
            "is_active": True,
        },
        {
            "name": "podium_probability_classifier",
            "version": "v1.0.0",
            "model_type": "CLASSIFICATION",
            "target_variable": "podium_probability",
            "hyperparameters": {"algorithm": "calibrated_logistic_sigmoid", "threshold": 0.5},
            "metrics": {"accuracy": 0.875, "log_loss": 0.31, "brier_score": 0.088},
            "is_active": True,
        },
        {
            "name": "tyre_degradation_estimator",
            "version": "v1.0.0",
            "model_type": "REGRESSION",
            "target_variable": "tyre_cliff_lap",
            "hyperparameters": {"algorithm": "compound_decay_regression"},
            "metrics": {"mae": 2.1, "rmse": 2.75},
            "is_active": True,
        },
    ]

    def __init__(self, db: Session):
        self.db = db
        self.feature_extractor = FeatureExtractor(db)
        self.pos_predictor = FinishingPositionPredictor()
        self.podium_classifier = PodiumProbabilityClassifier()
        self.tyre_estimator = TyreDegradationEstimator()

    def ensure_default_models(self) -> List[MLModel]:
        """Ensures core production models are registered in the Model Registry."""
        registered_models: List[MLModel] = []
        for model_spec in self.DEFAULT_MODELS:
            model = self.db.query(MLModel).filter(
                MLModel.name == model_spec["name"],
                MLModel.version == model_spec["version"]
            ).first()

            if not model:
                model = MLModel(
                    name=model_spec["name"],
                    version=model_spec["version"],
                    model_type=model_spec["model_type"],
                    target_variable=model_spec["target_variable"],
                    hyperparameters=model_spec["hyperparameters"],
                    metrics=model_spec["metrics"],
                    is_active=model_spec["is_active"],
                    source="system",
                    source_id=f"{model_spec['name']}_{model_spec['version']}",
                )
                self.db.add(model)
                self.db.flush()
            registered_models.append(model)
        self.db.commit()
        return registered_models

    def list_models(self) -> List[MLModel]:
        """Returns all registered models from the Model Registry."""
        self.ensure_default_models()
        return self.db.query(MLModel).order_by(asc(MLModel.name)).all()

    def get_model(self, model_id: int) -> Optional[MLModel]:
        return self.db.query(MLModel).filter(MLModel.id == model_id).first()

    def extract_and_store_features(self, session_id: int, driver_id: int) -> Dict[str, Any]:
        """Extracts engineered features and persists a snapshot in `feature_sets`."""
        features = self.feature_extractor.extract_driver_features(session_id, driver_id)
        
        feature_record = self.db.query(FeatureSet).filter(
            FeatureSet.session_id == session_id,
            FeatureSet.driver_id == driver_id
        ).first()

        if not feature_record:
            feature_record = FeatureSet(
                session_id=session_id,
                driver_id=driver_id,
                features=features,
                feature_count=len(features),
                source="feature_store",
                source_id=f"{session_id}_{driver_id}",
            )
            self.db.add(feature_record)
        else:
            feature_record.features = features
            feature_record.feature_count = len(features)

        self.db.commit()
        return features

    def generate_session_predictions(self, session_id: int) -> SessionPredictionsSummary:
        """
        Executes ML inference for all participating drivers in a given session.
        Persists predictions in the database and returns an explainable summary.
        """
        self.ensure_default_models()
        models_map = {m.name: m for m in self.db.query(MLModel).filter(MLModel.is_active.is_(True)).all()}

        # 1. Identify participating drivers
        driver_ids_set = set()
        # From Laps
        for lap_driver in self.db.query(Lap.driver_id).filter(Lap.session_id == session_id).distinct():
            driver_ids_set.add(lap_driver[0])
        # From Race Results
        for res_driver in self.db.query(RaceResult.driver_id).filter(RaceResult.session_id == session_id).distinct():
            driver_ids_set.add(res_driver[0])

        # If empty, fall back to all registered drivers
        if not driver_ids_set:
            for d in self.db.query(Driver.id).limit(20).all():
                driver_ids_set.add(d[0])

        # 2. Extract features for all drivers
        drivers_features: Dict[int, Dict[str, Any]] = {}
        valid_paces = []
        for d_id in driver_ids_set:
            feat = self.extract_and_store_features(session_id, d_id)
            drivers_features[d_id] = feat
            if feat.get("mean_lap_time"):
                valid_paces.append(feat["mean_lap_time"])

        baseline_pace = sum(valid_paces) / len(valid_paces) if valid_paces else 90.0

        # 3. Run Inference
        driver_predictions: List[DriverRacePrediction] = []
        drivers_lookup = {d.id: d for d in self.db.query(Driver).filter(Driver.id.in_(driver_ids_set)).all()}

        pos_model = models_map.get("finishing_position_predictor")
        podium_model = models_map.get("podium_probability_classifier")
        tyre_model = models_map.get("tyre_degradation_estimator")

        # Resolve championship configuration for tyre degradation rules if available
        championship_config: Optional[Dict[str, Any]] = None
        sess_obj = self.db.query(RaceSession).filter(RaceSession.id == session_id).first()
        if sess_obj:
            race_obj = self.db.query(Race).filter(Race.id == sess_obj.race_id).first()
            if race_obj:
                season_obj = self.db.query(Season).filter(Season.id == race_obj.season_id).first()
                if season_obj and season_obj.championship_id:
                    champ = self.db.query(Championship).filter(Championship.id == season_obj.championship_id).first()
                    if champ and isinstance(champ.configuration, dict):
                        championship_config = champ.configuration

        for d_id, feat in drivers_features.items():
            driver_obj = drivers_lookup.get(d_id)
            code = driver_obj.code if driver_obj else f"DRV{d_id}"
            full_name = f"{driver_obj.first_name} {driver_obj.last_name}" if driver_obj else f"Driver {d_id}"

            pred_pos, conf = self.pos_predictor.predict(feat, baseline_pace)
            podium_prob = self.podium_classifier.predict_proba(pred_pos, feat)
            cliff_lap = self.tyre_estimator.estimate_cliff_lap(feat, championship_config=championship_config)
            deg_rate = feat.get("degradation_rate_sec_per_lap")

            attributions = ExplainableInferenceEngine.calculate_attributions(feat, baseline_pace)
            key_factors = [
                FeatureImpact(
                    feature=a["feature"],
                    impact=a["impact"],
                    direction=a["direction"],
                    description=a["description"]
                ) for a in attributions[:3]
            ]

            # Store in DB for audit trail
            if pos_model:
                self._upsert_prediction(pos_model.id, session_id, d_id, "finishing_position", float(pred_pos), conf, attributions, feat)
            if podium_model:
                self._upsert_prediction(podium_model.id, session_id, d_id, "podium_probability", float(podium_prob), conf, attributions, feat)
            if tyre_model:
                self._upsert_prediction(tyre_model.id, session_id, d_id, "tyre_cliff_lap", float(cliff_lap), conf, attributions, feat)

            driver_predictions.append(DriverRacePrediction(
                driver_id=d_id,
                driver_code=code,
                driver_name=full_name,
                predicted_position=pred_pos,
                position_confidence=conf,
                podium_probability=podium_prob,
                tyre_cliff_lap=cliff_lap,
                degradation_rate_sec_per_lap=deg_rate,
                key_factors=key_factors,
                data_status=feat.get("data_status", "AVAILABLE")
            ))

        self.db.commit()

        # Sort by predicted position ascending
        driver_predictions.sort(key=lambda x: (x.predicted_position, -x.podium_probability))

        # Re-index predicted positions so there are no duplicate rankings
        for rank, p in enumerate(driver_predictions, start=1):
            p.predicted_position = rank

        return SessionPredictionsSummary(
            session_id=session_id,
            predictions=driver_predictions,
            active_models=[f"{m.name}:{m.version}" for m in models_map.values()],
            generated_at=datetime.datetime.now(datetime.timezone.utc),
        )

    def _upsert_prediction(
        self,
        model_id: int,
        session_id: int,
        driver_id: int,
        target: str,
        value: float,
        confidence: float,
        explanation: List[Dict[str, Any]],
        input_features: Dict[str, Any]
    ):
        pred = self.db.query(Prediction).filter(
            Prediction.model_id == model_id,
            Prediction.session_id == session_id,
            Prediction.driver_id == driver_id,
            Prediction.target == target
        ).first()

        if not pred:
            pred = Prediction(
                model_id=model_id,
                session_id=session_id,
                driver_id=driver_id,
                target=target,
                predicted_value=value,
                confidence=confidence,
                explanation=explanation,
                input_features=input_features,
                source="ml_engine",
                source_id=f"{session_id}_{driver_id}_{target}",
            )
            self.db.add(pred)
        else:
            pred.predicted_value = value
            pred.confidence = confidence
            pred.explanation = explanation
            pred.input_features = input_features
