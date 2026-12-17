from sqlalchemy import JSON, Boolean, Column, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from src.database import Base
from src.models.mixins import ProvenanceMixin, TimestampMixin


class MLModel(Base, TimestampMixin, ProvenanceMixin):
    """
    Model Registry entry tracking validated Machine Learning models,
    their versions, target objectives, hyperparameters, and offline evaluation metrics.
    """
    __tablename__ = "ml_models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    version = Column(String, nullable=False)
    model_type = Column(String, nullable=False)  # "REGRESSION", "CLASSIFICATION"
    target_variable = Column(String, nullable=False)
    hyperparameters = Column(JSON, nullable=True)
    metrics = Column(JSON, nullable=True)  # e.g., {"mae": 1.25, "accuracy": 0.88}
    is_active = Column(Boolean, nullable=False, default=True)

    predictions = relationship("Prediction", back_populates="model")

    __table_args__ = (
        UniqueConstraint("name", "version", name="uq_ml_model_name_version"),
    )


class FeatureSet(Base, TimestampMixin, ProvenanceMixin):
    """
    Normalized engineered feature vectors for a specific driver and session.
    Stored for reproducible model evaluation, training, and historical feature auditing.
    """
    __tablename__ = "feature_sets"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=False, index=True)
    
    features = Column(JSON, nullable=False)  # dict of {feature_name: value}
    feature_count = Column(Integer, nullable=False, default=0)

    session = relationship("Session")
    driver = relationship("Driver")

    __table_args__ = (
        UniqueConstraint("session_id", "driver_id", name="uq_feature_set_session_driver"),
    )


class Prediction(Base, TimestampMixin, ProvenanceMixin):
    """
    Inference results produced by validated ML models.
    MUST NEVER be mixed with authoritative observed race results or derived analytics.
    Always includes confidence scores and Explainable AI (XAI) feature attribution breakdown.
    """
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    model_id = Column(Integer, ForeignKey("ml_models.id"), nullable=False, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=False, index=True)

    target = Column(String, nullable=False)  # e.g., "finishing_position", "podium_probability"
    predicted_value = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)  # 0.0 to 1.0
    explanation = Column(JSON, nullable=True)  # list of feature impacts e.g. [{"feature": "pace", "impact": 0.5}]
    input_features = Column(JSON, nullable=True)  # snapshot of features used for inference

    model = relationship("MLModel", back_populates="predictions")
    session = relationship("Session")
    driver = relationship("Driver")

    __table_args__ = (
        UniqueConstraint("model_id", "session_id", "driver_id", "target", name="uq_prediction_unique"),
    )
