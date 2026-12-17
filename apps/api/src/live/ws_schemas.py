import enum
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class WSEventType(str, enum.Enum):
    CONNECTION_STATUS = "connection_status"
    INITIAL_SNAPSHOT = "initial_snapshot"
    TIMING_UPDATE = "timing_update"
    LAP_COMPLETED = "lap_completed"
    RACE_CONTROL = "race_control"
    PIT_ALERT = "pit_alert"
    TELEMETRY_UPDATE = "telemetry_update"
    WEATHER_UPDATE = "weather_update"
    SESSION_STATUS = "session_status"
    PONG = "pong"
    ERROR = "error"


class WSErrorCode(str, enum.Enum):
    UNAUTHORIZED = "UNAUTHORIZED"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    INVALID_PAYLOAD = "INVALID_PAYLOAD"
    SUBSCRIPTION_FORBIDDEN = "SUBSCRIPTION_FORBIDDEN"
    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    QUEUE_OVERFLOW = "QUEUE_OVERFLOW"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class WebSocketEnvelope(BaseModel):
    version: str = "1"
    type: str
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    session_id: Optional[int] = None
    sequence: Optional[int] = None
    payload: Dict[str, Any] = Field(default_factory=dict)


class WSInboundMessage(BaseModel):
    type: str
    token: Optional[str] = None
    session_id: Optional[int] = None
    driver_1: Optional[str] = None
    driver_2: Optional[str] = None
