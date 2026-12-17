from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import asc
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.models.telemetry import Lap, PitStop, Stint, TelemetryRecord
from src.schemas.telemetry import LapResponse, PitStopResponse, StintResponse, TelemetryDataResponse

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

@router.get("/sessions/{session_id}/laps", response_model=List[LapResponse])
def get_laps(
    session_id: int, 
    driver_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Lap).filter(Lap.session_id == session_id)
    if driver_id:
        query = query.filter(Lap.driver_id == driver_id)
    return query.order_by(asc(Lap.driver_id), asc(Lap.lap_number)).all()

@router.get("/sessions/{session_id}/stints", response_model=List[StintResponse])
def get_stints(
    session_id: int, 
    driver_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Stint).filter(Stint.session_id == session_id)
    if driver_id:
        query = query.filter(Stint.driver_id == driver_id)
    return query.order_by(asc(Stint.driver_id), asc(Stint.stint_number)).all()

@router.get("/sessions/{session_id}/pit-stops", response_model=List[PitStopResponse])
def get_pit_stops(
    session_id: int, 
    driver_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(PitStop).filter(PitStop.session_id == session_id)
    if driver_id:
        query = query.filter(PitStop.driver_id == driver_id)
    return query.order_by(asc(PitStop.driver_id), asc(PitStop.lap_number)).all()

@router.get("/sessions/{session_id}/drivers/{driver_id}/car-data", response_model=TelemetryDataResponse)
def get_car_telemetry(
    session_id: int, 
    driver_id: int,
    limit: int = Query(5000, description="Max records to return to prevent massive payload"),
    db: Session = Depends(get_db)
):
    """
    Returns car telemetry for a specific driver in a session.
    Using a limit to prevent memory bloat, but allows the UI to chunk or request a reasonable amount.
    """
    records = db.query(TelemetryRecord).filter(
        TelemetryRecord.session_id == session_id,
        TelemetryRecord.driver_id == driver_id
    ).order_by(asc(TelemetryRecord.timestamp)).limit(limit).all()
    
    return TelemetryDataResponse(
        session_id=session_id,
        driver_id=driver_id,
        records=records
    )
