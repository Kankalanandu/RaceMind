from typing import List, Optional

from pydantic import BaseModel


class TimingTowerEntry(BaseModel):
    position: int
    driver_id: int
    driver_code: str
    driver_name: str
    constructor_name: str
    gap_to_leader: Optional[float] = None
    interval_to_ahead: Optional[float] = None
    last_lap_time: Optional[float] = None
    best_lap_time: Optional[float] = None
    current_lap: int
    current_compound: Optional[str] = "MEDIUM"
    tyre_age: int = 0
    pit_stops: int = 0
    s1_status: str = "NONE"  # PURPLE, GREEN, YELLOW, NONE
    s2_status: str = "NONE"
    s3_status: str = "NONE"
    status: str = "RUNNING"  # RUNNING, IN_PIT, OUT


class LiveSessionState(BaseModel):
    session_id: int
    session_name: str
    race_name: str
    circuit_name: str
    current_lap: int
    total_laps: int
    track_status: str = "GREEN"  # GREEN, YELLOW, SC, VSC, RED
    safety_car: str = "NONE"    # NONE, FULL, VSC
    air_temp: float = 24.5
    track_temp: float = 38.2
    session_time_seconds: float = 0.0
    is_replay: bool = True
    total_drivers: int = 0


class LiveRaceControlItem(BaseModel):
    id: int
    timestamp: str
    lap_number: Optional[int] = None
    category: str
    message: str


class TelemetryPoint(BaseModel):
    distance: float
    driver_1_speed: Optional[int] = None
    driver_2_speed: Optional[int] = None
    driver_1_throttle: Optional[int] = None
    driver_2_throttle: Optional[int] = None
    driver_1_brake: Optional[int] = None
    driver_2_brake: Optional[int] = None
    speed_delta: Optional[int] = None


class LiveTelemetryComparison(BaseModel):
    session_id: int
    lap_number: int
    driver_1: str
    driver_2: str
    samples: List[TelemetryPoint]
    status: str = "AVAILABLE"
    provenance: str = "REAL"


class UndercutThreat(BaseModel):
    driver_code: str
    gap_seconds: float
    threat_level: str  # HIGH, MODERATE, LOW
    projected_gain_seconds: float


class LivePitWindowAlert(BaseModel):
    driver_code: str
    pit_window_status: str  # OPEN, PENDING, CLOSED
    recommended_lap: int
    estimated_pit_loss: float = 21.5
    undercut_threats: List[UndercutThreat] = []
