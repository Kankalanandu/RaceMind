from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.deps import get_current_superuser, get_db
from src.live.connection_manager import connection_manager
from src.live.event_bus import event_bus
from src.live.schemas import (
    LivePitWindowAlert,
    LiveRaceControlItem,
    LiveSessionState,
    LiveTelemetryComparison,
    TimingTowerEntry,
)
from src.live.service import live_race_service
from src.models.user import User

router = APIRouter(prefix="/live", tags=["Live Race Intelligence"])


@router.get("/ws-metrics")
def get_live_ws_metrics(current_user: User = Depends(get_current_superuser)):
    """
    Observability metrics for real-time WebSocket connection manager (superuser-restricted).
    """
    return connection_manager.get_metrics()


@router.get("/sessions/{session_id}/state", response_model=LiveSessionState)
def get_live_session_state(
    session_id: int,
    lap: Optional[int] = Query(None, description="Optional target lap number"),
    db: Session = Depends(get_db),
):
    """
    Retrieve real-time session state, track status, weather, and current progress.
    """
    return live_race_service.get_session_state(db=db, session_id=session_id, lap=lap)


@router.get("/sessions/{session_id}/timing-tower", response_model=List[TimingTowerEntry])
def get_live_timing_tower(
    session_id: int,
    lap: Optional[int] = Query(None, description="Optional target lap number"),
    db: Session = Depends(get_db),
):
    """
    Retrieve full timing tower with positions, gaps, intervals, sector colors, and tyre compounds.
    """
    return live_race_service.get_timing_tower(db=db, session_id=session_id, lap=lap)


@router.get("/sessions/{session_id}/race-control", response_model=List[LiveRaceControlItem])
def get_live_race_control(
    session_id: int,
    lap: Optional[int] = Query(None, description="Optional target lap number"),
    db: Session = Depends(get_db),
):
    """
    Retrieve live race control events (flags, safety cars, investigations).
    """
    return live_race_service.get_race_control(db=db, session_id=session_id, lap=lap)


@router.get("/sessions/{session_id}/pit-alerts", response_model=List[LivePitWindowAlert])
def get_live_pit_alerts(
    session_id: int,
    lap: Optional[int] = Query(None, description="Optional target lap number"),
    db: Session = Depends(get_db),
):
    """
    Retrieve strategic pit window alerts and real-time undercut threats.
    """
    return live_race_service.get_pit_alerts(db=db, session_id=session_id, lap=lap)


@router.get("/sessions/{session_id}/telemetry-comparison", response_model=LiveTelemetryComparison)
def get_live_telemetry_comparison(
    session_id: int,
    driver_1: str = Query("VER", description="Driver 1 three-letter code"),
    driver_2: str = Query("HAM", description="Driver 2 three-letter code"),
    lap: Optional[int] = Query(None, description="Optional target lap number"),
    db: Session = Depends(get_db),
):
    """
    Retrieve head-to-head live telemetry traces (speed, throttle, brake, delta).
    """
    return live_race_service.get_telemetry_comparison(
        db=db,
        session_id=session_id,
        driver_1_code=driver_1,
        driver_2_code=driver_2,
        lap=lap,
    )


@router.post("/sessions/{session_id}/tick", response_model=LiveSessionState)
async def advance_session_tick(
    session_id: int,
    step: int = Query(1, description="Number of laps to step forward"),
    db: Session = Depends(get_db),
):
    """
    Advance the session replay clock by specified steps and broadcast updates.
    """
    total_laps = live_race_service._get_total_laps(db, session_id)
    live_race_service.advance_replay_lap(session_id, step=step, max_laps=total_laps)
    state = live_race_service.get_session_state(db=db, session_id=session_id)
    timing = live_race_service.get_timing_tower(db=db, session_id=session_id)
    race_ctrl = live_race_service.get_race_control(db=db, session_id=session_id)
    pit = live_race_service.get_pit_alerts(db=db, session_id=session_id)

    # Broadcast real-time updates over WebSocket event bus
    await event_bus.publish_session_state(session_id, state.model_dump())
    await event_bus.publish_timing_update(session_id, [t.model_dump() for t in timing])
    await event_bus.publish(session_id, "race_control", {"race_control": [rc.model_dump() for rc in race_ctrl]})
    await event_bus.publish(session_id, "pit_alerts", {"pit_alerts": [p.model_dump() for p in pit]})
    return state


@router.post("/sessions/{session_id}/set-lap", response_model=LiveSessionState)
async def set_session_lap(
    session_id: int,
    lap: int = Query(..., description="Target lap to seek to"),
    db: Session = Depends(get_db),
):
    """
    Seek directly to a specific lap in the session replay and broadcast updates.
    """
    total_laps = live_race_service._get_total_laps(db, session_id)
    live_race_service.set_replay_lap(session_id, lap=lap, max_laps=total_laps)
    state = live_race_service.get_session_state(db=db, session_id=session_id)
    timing = live_race_service.get_timing_tower(db=db, session_id=session_id)
    await event_bus.publish_session_state(session_id, state.model_dump())
    await event_bus.publish_timing_update(session_id, [t.model_dump() for t in timing])
    return state


@router.post("/sessions/{session_id}/reset", response_model=LiveSessionState)
async def reset_session_replay(
    session_id: int,
    db: Session = Depends(get_db),
):
    """
    Reset the session replay clock to lap 1 and broadcast updates.
    """
    live_race_service.reset_replay_lap(session_id)
    state = live_race_service.get_session_state(db=db, session_id=session_id, lap=1)
    timing = live_race_service.get_timing_tower(db=db, session_id=session_id, lap=1)
    await event_bus.publish_session_state(session_id, state.model_dump())
    await event_bus.publish_timing_update(session_id, [t.model_dump() for t in timing])
    return state
