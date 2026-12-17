"""
Strategy Service — constructs observed strategy timelines from canonical data.

This service aggregates Laps, Stints, PitStops, and RaceControlEvents into a
unified strategy timeline for a given driver in a session. All events represent
OBSERVED facts, not derived analytics, predictions, or simulations.
"""
import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict
from sqlalchemy import asc
from sqlalchemy.orm import Session

from src.models.telemetry import Lap, PitStop, RaceControlEvent, Stint


class StrategyEventType(str, Enum):
    STINT_START = "STINT_START"
    PIT_STOP = "PIT_STOP"
    RACE_CONTROL = "RACE_CONTROL"
    LAP = "LAP"


class StrategyEvent(BaseModel):
    """A single event on the strategy timeline."""
    model_config = ConfigDict(from_attributes=True)

    event_type: StrategyEventType
    lap_number: Optional[int] = None
    timestamp: Optional[datetime.datetime] = None
    description: str
    detail: Optional[dict] = None


class StrategyTimeline(BaseModel):
    """Complete observed strategy timeline for a driver in a session."""
    session_id: int
    driver_id: int
    events: List[StrategyEvent]
    total_laps: int = 0
    total_pit_stops: int = 0
    total_stints: int = 0


class TelemetryAnalytics(BaseModel):
    """Deterministic analytics derived from telemetry data."""
    session_id: int
    driver_id: int
    max_speed: Optional[int] = None
    avg_speed: Optional[float] = None
    total_samples: int = 0
    brake_events: int = 0
    avg_throttle: Optional[float] = None
    gear_distribution: Optional[dict] = None
    data_status: str = "AVAILABLE"


class StrategyService:
    def __init__(self, db: Session):
        self.db = db

    def build_strategy_timeline(self, session_id: int, driver_id: int) -> StrategyTimeline:
        """
        Build a chronological strategy timeline from observed data.
        Merges stint starts, pit stops, and race control events into a single ordered sequence.
        """
        events: List[StrategyEvent] = []

        # 1. Stints
        stints = self.db.query(Stint).filter(
            Stint.session_id == session_id,
            Stint.driver_id == driver_id
        ).order_by(asc(Stint.stint_number)).all()

        for stint in stints:
            compound_label = stint.compound or "UNKNOWN"
            tyre_age = f" (tyre age: {stint.tyre_age_at_start} laps)" if stint.tyre_age_at_start is not None else ""
            events.append(StrategyEvent(
                event_type=StrategyEventType.STINT_START,
                lap_number=stint.lap_start,
                description=f"Stint {stint.stint_number} — {compound_label}{tyre_age}",
                detail={
                    "stint_number": stint.stint_number,
                    "compound": stint.compound,
                    "lap_start": stint.lap_start,
                    "lap_end": stint.lap_end,
                    "tyre_age_at_start": stint.tyre_age_at_start,
                    "stint_length": stint.lap_end - stint.lap_start + 1 if stint.lap_end and stint.lap_start else None,
                }
            ))

        # 2. Pit stops
        pit_stops = self.db.query(PitStop).filter(
            PitStop.session_id == session_id,
            PitStop.driver_id == driver_id
        ).order_by(asc(PitStop.lap_number)).all()

        for pit in pit_stops:
            pit_dur = f"{pit.pit_duration:.1f}s" if pit.pit_duration is not None else "N/A"
            events.append(StrategyEvent(
                event_type=StrategyEventType.PIT_STOP,
                lap_number=pit.lap_number,
                description=f"Pit Stop — Lap {pit.lap_number} ({pit_dur})",
                detail={
                    "lap_number": pit.lap_number,
                    "pit_duration": pit.pit_duration,
                    "lane_duration": pit.lane_duration,
                }
            ))

        # 3. Race control events (session-wide, not driver-specific)
        rc_events = self.db.query(RaceControlEvent).filter(
            RaceControlEvent.session_id == session_id,
        ).order_by(asc(RaceControlEvent.timestamp)).all()

        for rc in rc_events:
            events.append(StrategyEvent(
                event_type=StrategyEventType.RACE_CONTROL,
                lap_number=rc.lap_number,
                timestamp=rc.timestamp,
                description=f"{rc.category}: {rc.message or ''}".strip(),
                detail={
                    "category": rc.category,
                    "message": rc.message,
                }
            ))

        # Sort by lap_number (primary), then by event_type priority
        type_priority = {
            StrategyEventType.RACE_CONTROL: 0,
            StrategyEventType.PIT_STOP: 1,
            StrategyEventType.STINT_START: 2,
            StrategyEventType.LAP: 3,
        }
        events.sort(key=lambda e: (e.lap_number or 0, type_priority.get(e.event_type, 99)))

        return StrategyTimeline(
            session_id=session_id,
            driver_id=driver_id,
            events=events,
            total_laps=self.db.query(Lap).filter(
                Lap.session_id == session_id,
                Lap.driver_id == driver_id
            ).count(),
            total_pit_stops=len(pit_stops),
            total_stints=len(stints),
        )

    def get_telemetry_analytics(self, session_id: int, driver_id: int) -> TelemetryAnalytics:
        """
        Calculate deterministic analytics from telemetry data using database-side aggregation.
        """
        from sqlalchemy import func

        from src.models.telemetry import TelemetryRecord

        row = self.db.query(
            func.max(TelemetryRecord.speed).label("max_speed"),
            func.avg(TelemetryRecord.speed).label("avg_speed"),
            func.count(TelemetryRecord.id).label("total_samples"),
            func.avg(TelemetryRecord.throttle).label("avg_throttle"),
        ).filter(
            TelemetryRecord.session_id == session_id,
            TelemetryRecord.driver_id == driver_id
        ).first()

        if not row or not row.total_samples:
            return TelemetryAnalytics(
                session_id=session_id,
                driver_id=driver_id,
                data_status="UNAVAILABLE"
            )

        # Brake events: count transitions where brake > 0
        brake_count = self.db.query(func.count(TelemetryRecord.id)).filter(
            TelemetryRecord.session_id == session_id,
            TelemetryRecord.driver_id == driver_id,
            TelemetryRecord.brake > 0
        ).scalar() or 0

        # Gear distribution via database grouping
        gear_rows = self.db.query(
            TelemetryRecord.gear,
            func.count(TelemetryRecord.id).label("cnt")
        ).filter(
            TelemetryRecord.session_id == session_id,
            TelemetryRecord.driver_id == driver_id,
            TelemetryRecord.gear.isnot(None)
        ).group_by(TelemetryRecord.gear).all()

        gear_dist = {str(g.gear): g.cnt for g in gear_rows} if gear_rows else None

        return TelemetryAnalytics(
            session_id=session_id,
            driver_id=driver_id,
            max_speed=row.max_speed,
            avg_speed=round(float(row.avg_speed), 1) if row.avg_speed else None,
            total_samples=row.total_samples,
            brake_events=brake_count,
            avg_throttle=round(float(row.avg_throttle), 1) if row.avg_throttle else None,
            gear_distribution=gear_dist,
        )
