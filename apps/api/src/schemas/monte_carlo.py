from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class GridDriverDefinition(BaseModel):
    driver_id: int
    base_clean_air_pace: float
    starting_position: int
    base_strategy: List[Dict[str, Any]]

class StochasticParams(BaseModel):
    lap_time_std_dev: float = 0.3
    pit_stop_std_dev: float = 0.8
    tyre_deg_std_dev_multiplier: float = 0.15
    failure_probability: float = 0.005

class MonteCarloScenarioCreate(BaseModel):
    name: str
    description: Optional[str] = None
    session_id: int
    grid_definition: List[GridDriverDefinition]
    base_parameters: Optional[Dict[str, Any]] = None
    stochastic_parameters: Optional[StochasticParams] = None
    num_simulations: int = Field(default=100, ge=1, le=10000)
    seed: Optional[int] = None

class MonteCarloScenarioResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    session_id: int
    grid_definition: List[Dict[str, Any]]
    base_parameters: Optional[Dict[str, Any]] = None
    stochastic_parameters: Optional[Dict[str, Any]] = None
    num_simulations: int
    seed: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)

class MonteCarloJobResponse(BaseModel):
    id: int
    scenario_id: int
    status: str
    progress_percent: float
    error_message: Optional[str] = None
    statistical_results: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)
