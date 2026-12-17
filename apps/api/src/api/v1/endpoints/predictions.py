from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.ml.service import MLService
from src.models.event import Session as RaceSession
from src.schemas.ml import FeatureSetResponse, SessionPredictionsSummary

router = APIRouter(prefix="/predictions", tags=["Predictions & AI/ML"])


@router.get("/sessions/{session_id}", response_model=SessionPredictionsSummary)
def get_session_predictions(session_id: int, db: Session = Depends(get_db)):
    """
    Returns AI/ML predictions for all participating drivers in a session.
    All returned predictions are clearly identified with confidence scores,
    active model versions, and Explainable AI (XAI) feature attributions.

    PREDICTION (AI/ML) — Statistical model estimation. Not an observed race result.
    """
    session = db.query(RaceSession).filter(RaceSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    service = MLService(db)
    return service.generate_session_predictions(session_id)


@router.post("/sessions/{session_id}/generate", response_model=SessionPredictionsSummary)
def generate_session_predictions(session_id: int, db: Session = Depends(get_db)):
    """
    Triggers an on-demand inference run for a given session.
    Extracts features from canonical data, evaluates registered models,
    stores predictions in the database, and returns the explainable results.
    """
    session = db.query(RaceSession).filter(RaceSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    service = MLService(db)
    return service.generate_session_predictions(session_id)


@router.get("/sessions/{session_id}/drivers/{driver_id}/features", response_model=FeatureSetResponse)
def get_driver_features(session_id: int, driver_id: int, db: Session = Depends(get_db)):
    """
    Returns the engineered feature set for a specific driver and session,
    enabling feature auditing and reproducibility.
    """
    service = MLService(db)
    features = service.extract_and_store_features(session_id, driver_id)
    return FeatureSetResponse(
        id=0,
        session_id=session_id,
        driver_id=driver_id,
        feature_count=len(features),
        features=features
    )
