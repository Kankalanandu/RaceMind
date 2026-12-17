
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.strategy.service import StrategyService, StrategyTimeline, TelemetryAnalytics

router = APIRouter(prefix="/strategy", tags=["strategy"])


@router.get("/sessions/{session_id}/drivers/{driver_id}/timeline", response_model=StrategyTimeline)
def get_strategy_timeline(
    session_id: int,
    driver_id: int,
    db: Session = Depends(get_db),
):
    """
    Returns the observed strategy timeline for a driver in a session.
    Merges stints, pit stops, and race control events into a chronological sequence.
    All events are OBSERVED facts — no predictions or simulated alternatives.
    """
    service = StrategyService(db)
    return service.build_strategy_timeline(session_id, driver_id)


@router.get("/sessions/{session_id}/drivers/{driver_id}/telemetry-analytics", response_model=TelemetryAnalytics)
def get_telemetry_analytics(
    session_id: int,
    driver_id: int,
    db: Session = Depends(get_db),
):
    """
    Returns deterministic telemetry analytics for a driver in a session.
    Max speed, average speed, brake events, throttle usage, gear distribution.
    All metrics are derived from observed telemetry — no predictions.
    """
    service = StrategyService(db)
    return service.get_telemetry_analytics(session_id, driver_id)
