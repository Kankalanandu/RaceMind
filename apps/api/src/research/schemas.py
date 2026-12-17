import enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class ResearchDimension(str, enum.Enum):
    DRIVER = "driver"
    CONSTRUCTOR = "constructor"
    CIRCUIT = "circuit"
    SEASON = "season"


class ResearchMetric(str, enum.Enum):
    POINTS = "points"
    AVG_FINISH = "avg_finish"
    WIN_RATE = "win_rate"
    PODIUM_RATE = "podium_rate"
    DNF_COUNT = "dnf_count"
    AVG_LAP_TIME = "avg_lap_time"
    TOTAL_LAPS = "total_laps"
    AVG_PIT_DURATION = "avg_pit_duration"


class ResearchGroupBy(str, enum.Enum):
    NONE = "none"
    RACE = "race"
    DRIVER = "driver"
    CONSTRUCTOR = "constructor"
    CIRCUIT = "circuit"


class MetricQueryRequest(BaseModel):
    dimension: ResearchDimension
    metric: ResearchMetric
    filter_season_id: Optional[int] = None
    filter_race_id: Optional[int] = None
    filter_circuit_id: Optional[int] = None
    filter_driver_id: Optional[int] = None
    filter_constructor_id: Optional[int] = None
    group_by: Optional[ResearchGroupBy] = ResearchGroupBy.NONE


class QueryProvenance(BaseModel):
    metric: str
    dimension: str
    group_by: str
    filters_applied: Dict[str, Any]
    data_source: str = "canonical_authoritative_database"
    data_quality_status: str = "VERIFIED"
    records_aggregated: int
    execution_time_ms: float
    semantic_invariant: str = "OBSERVED FACT != PREDICTION != SIMULATION"


class MetricQueryResultItem(BaseModel):
    label: str
    entity_id: Optional[int] = None
    secondary_label: Optional[str] = None
    value: Optional[float] = None
    formatted_value: str
    sample_size: int = 0


class MetricQueryResponse(BaseModel):
    provenance: QueryProvenance
    results: List[MetricQueryResultItem]


class EntityComparisonRequest(BaseModel):
    entity_type: ResearchDimension
    entity_id_1: int
    entity_id_2: int
    season_id: Optional[int] = None


class EntityMetricCard(BaseModel):
    metric_name: str
    display_name: str
    value_1: Optional[float] = None
    formatted_1: str
    value_2: Optional[float] = None
    formatted_2: str
    winning_entity: Optional[int] = None  # 1, 2, or None for tie


class EntityComparisonResponse(BaseModel):
    entity_type: str
    entity_1: Dict[str, Any]
    entity_2: Dict[str, Any]
    metrics: List[EntityMetricCard]
    provenance: Dict[str, Any]
