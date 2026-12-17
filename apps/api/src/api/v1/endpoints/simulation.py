from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.models.simulation import SimulationResult
from src.schemas.monte_carlo import (
    MonteCarloJobResponse,
    MonteCarloScenarioCreate,
    MonteCarloScenarioResponse,
)
from src.schemas.simulation import (
    PresetScenario,
    ScenarioCreateRequest,
    ScenarioResponse,
    SimulationResultResponse,
)
from src.simulation.monte_carlo_service import MonteCarloService, run_monte_carlo_job_sync
from src.simulation.service import SimulationService

router = APIRouter(prefix="/simulations", tags=["Simulation Engine"])


@router.post("/scenarios", response_model=ScenarioResponse)
def create_scenario(req: ScenarioCreateRequest, db: Session = Depends(get_db)):
    """
    Creates a new counterfactual simulation scenario comparing a baseline strategy
    against an alternative hypothetical strategy.
    """
    service = SimulationService(db)
    scenario = service.create_scenario(
        name=req.name,
        session_id=req.session_id,
        driver_id=req.driver_id,
        base_strategy=[s.model_dump() for s in req.base_strategy],
        counterfactual_strategy=[s.model_dump() for s in req.counterfactual_strategy],
        description=req.description,
        parameters=req.parameters,
    )
    return scenario


@router.get("/scenarios/{scenario_id}", response_model=ScenarioResponse)
def get_scenario(scenario_id: int, db: Session = Depends(get_db)):
    service = SimulationService(db)
    scenario = service.get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return scenario


@router.post("/scenarios/{scenario_id}/run", response_model=SimulationResultResponse)
def run_simulation(scenario_id: int, db: Session = Depends(get_db)):
    """
    Executes the deterministic simulation engine on the designated scenario,
    computing lap-by-lap time projections, cumulative deltas, and strategic verdicts.
    """
    service = SimulationService(db)
    try:
        result = service.run_scenario(scenario_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/scenarios/{scenario_id}/results", response_model=SimulationResultResponse)
def get_simulation_results(scenario_id: int, db: Session = Depends(get_db)):
    result = db.query(SimulationResult).filter(SimulationResult.scenario_id == scenario_id).first()
    if not result:
        # If not yet run, run automatically
        service = SimulationService(db)
        try:
            result = service.run_scenario(scenario_id)
        except ValueError as e:
            raise HTTPException(status_code=404, detail=str(e))
    return result


@router.get("/sessions/{session_id}/drivers/{driver_id}/presets", response_model=List[PresetScenario])
def get_presets(session_id: int, driver_id: int, db: Session = Depends(get_db)):
    """
    Returns ready-to-run counterfactual scenario presets (Undercut, VSC, 2-Stop Sprint)
    tailored to the designated session and driver.
    """
    service = SimulationService(db)
    presets = service.get_session_presets(session_id, driver_id)
    return presets

# --- Monte Carlo Endpoints ---

@router.post("/monte-carlo/scenarios", response_model=MonteCarloScenarioResponse)
def create_monte_carlo_scenario(req: MonteCarloScenarioCreate, db: Session = Depends(get_db)):
    """
    Creates a new multi-car probabilistic Monte Carlo scenario.
    """
    service = MonteCarloService(db)
    grid_def = [g.model_dump() for g in req.grid_definition]
    stoch_params = req.stochastic_parameters.model_dump() if req.stochastic_parameters else {}
    
    try:
        scenario = service.create_scenario(
            name=req.name,
            description=req.description,
            session_id=req.session_id,
            grid_definition=grid_def,
            base_parameters=req.base_parameters,
            stochastic_parameters=stoch_params,
            num_simulations=req.num_simulations,
            seed=req.seed,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return scenario

@router.post("/monte-carlo/scenarios/{scenario_id}/jobs", response_model=MonteCarloJobResponse)
def start_monte_carlo_job(scenario_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Starts a background Monte Carlo job.
    """
    service = MonteCarloService(db)
    try:
        job = service.create_job(scenario_id)
        background_tasks.add_task(run_monte_carlo_job_sync, job.id)
        return job
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/monte-carlo/jobs/{job_id}", response_model=MonteCarloJobResponse)
def get_monte_carlo_job(job_id: int, db: Session = Depends(get_db)):
    """
    Polls the status and results of a Monte Carlo background job.
    """
    service = MonteCarloService(db)
    job = service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
