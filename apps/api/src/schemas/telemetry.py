import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class LapResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    driver_id: int
    lap_number: int
    lap_duration: Optional[float] = None
    sector_1_duration: Optional[float] = None
    sector_2_duration: Optional[float] = None
    sector_3_duration: Optional[float] = None
    is_pit_out_lap: Optional[bool] = None


class StintResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    driver_id: int
    stint_number: int
    compound: Optional[str] = None
    lap_start: int
    lap_end: int
    tyre_age_at_start: Optional[int] = None


class PitStopResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    driver_id: int
    lap_number: int
    pit_duration: Optional[float] = None
    lane_duration: Optional[float] = None


class TelemetryRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    timestamp: datetime.datetime
    speed: Optional[int] = None
    throttle: Optional[int] = None
    brake: Optional[int] = None
    rpm: Optional[int] = None
    gear: Optional[int] = None
    drs: Optional[int] = None


class TelemetryDataResponse(BaseModel):
    session_id: int
    driver_id: int
    records: List[TelemetryRecordResponse]
