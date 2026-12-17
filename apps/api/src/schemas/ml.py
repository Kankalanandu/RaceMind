import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class MLModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    version: str
    model_type: str
    target_variable: str
    hyperparameters: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None
    is_active: bool


class FeatureSetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    driver_id: int
    feature_count: int
    features: Dict[str, Any]


class FeatureImpact(BaseModel):
    feature: str
    impact: float
    direction: str  # "positive", "negative", "neutral"
    description: Optional[str] = None


class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    model_id: int
    session_id: int
    driver_id: int
    target: str
    predicted_value: float
    confidence: float
    explanation: Optional[List[Dict[str, Any]]] = None
    input_features: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime.datetime] = None


class DriverRacePrediction(BaseModel):
    driver_id: int
    driver_code: str
    driver_name: str
    predicted_position: int
    position_confidence: float
    podium_probability: float
    tyre_cliff_lap: Optional[int] = None
    degradation_rate_sec_per_lap: Optional[float] = None
    key_factors: List[FeatureImpact] = []
    data_status: str = "AVAILABLE"


class SessionPredictionsSummary(BaseModel):
    session_id: int
    predictions: List[DriverRacePrediction]
    active_models: List[str]
    generated_at: datetime.datetime
    disclaimer: str = "PREDICTION (AI/ML) — Statistical model estimation. Not an observed race result."
