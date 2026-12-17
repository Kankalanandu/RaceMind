import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class DataStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    PARTIAL = "PARTIAL"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    UNAVAILABLE = "UNAVAILABLE"

class MetricScope(BaseModel):
    season_id: Optional[int] = None
    race_id: Optional[int] = None
    session_id: Optional[int] = None
    driver_id: Optional[int] = None
    constructor_id: Optional[int] = None
    circuit_id: Optional[int] = None

class AnalyticsMetric(BaseModel):
    metric: str
    value: Any
    unit: str
    scope: MetricScope
    data_status: DataStatus
    calculated_at: str = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())

class DriverSeasonPerformance(BaseModel):
    driver_id: int
    season_id: int
    total_points: AnalyticsMetric
    average_finish: AnalyticsMetric
    dnf_count: AnalyticsMetric

class ConstructorSeasonPerformance(BaseModel):
    constructor_id: int
    season_id: int
    total_points: AnalyticsMetric
    average_finish: AnalyticsMetric
