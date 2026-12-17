import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class StintSpec(BaseModel):
    stint_number: int
    compound: str
    lap_start: int
    lap_end: int
    tyre_age_at_start: Optional[int] = 0


class ScenarioCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    session_id: int
    driver_id: int
    base_strategy: List[StintSpec]
    counterfactual_strategy: List[StintSpec]
    parameters: Optional[Dict[str, Any]] = None


class ScenarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    session_id: int
    driver_id: int
    base_strategy: List[Dict[str, Any]]
    counterfactual_strategy: List[Dict[str, Any]]
    parameters: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime.datetime] = None


class LapProjectionItem(BaseModel):
    lap_number: int
    sim_compound: str
    base_compound: str
    sim_lap_time: float
    base_lap_time: float
    cumulative_delta: float
    track_status: str


class SimulationResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scenario_id: int
    simulated_total_time: float
    delta_to_baseline: float
    simulated_finish_position: int
    position_delta: int
    outcome_verdict: str
    lap_by_lap_projection: List[Dict[str, Any]]
    summary: Optional[str] = None
    disclaimer: str = 'SIMULATION (COUNTERFACTUAL) — Synthetic "what-if" model. Not an observed or predicted result.'


class PresetScenario(BaseModel):
    id: str
    name: str
    description: str
    base_strategy: List[Dict[str, Any]]
    counterfactual_strategy: List[Dict[str, Any]]
    parameters: Dict[str, Any]
