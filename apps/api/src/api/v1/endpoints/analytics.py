from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.analytics.schemas import ConstructorSeasonPerformance, DriverSeasonPerformance
from src.analytics.service import AnalyticsService
from src.api.deps import get_db

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/seasons/{season_id}/drivers/{driver_id}", response_model=DriverSeasonPerformance)
def get_driver_season_analytics(season_id: int, driver_id: int, db: Session = Depends(get_db)):
    """Retrieve deterministic analytics for a driver over a specific season."""
    service = AnalyticsService(db)
    return service.calculate_driver_season_performance(season_id, driver_id)

@router.get("/seasons/{season_id}/constructors/{constructor_id}", response_model=ConstructorSeasonPerformance)
def get_constructor_season_analytics(season_id: int, constructor_id: int, db: Session = Depends(get_db)):
    """Retrieve deterministic analytics for a constructor over a specific season."""
    service = AnalyticsService(db)
    return service.calculate_constructor_season_performance(season_id, constructor_id)
