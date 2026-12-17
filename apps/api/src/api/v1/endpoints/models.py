from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.ml.service import MLService
from src.schemas.ml import MLModelResponse

router = APIRouter(prefix="/models", tags=["Model Registry"])


@router.get("", response_model=List[MLModelResponse])
def list_models(db: Session = Depends(get_db)):
    """
    Returns all registered ML and statistical models from the Model Registry,
    including version metadata, hyperparameters, and offline evaluation metrics.
    """
    service = MLService(db)
    return service.list_models()


@router.get("/{model_id}", response_model=MLModelResponse)
def get_model(model_id: int, db: Session = Depends(get_db)):
    """
    Returns a specific model from the Model Registry.
    """
    service = MLService(db)
    model = service.get_model(model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    return model
