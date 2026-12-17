import logging
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.database import SessionLocal
from src.models.event import Session as RaceSession
from src.models.monte_carlo import MonteCarloJob, MonteCarloScenario
from src.models.telemetry import Lap
from src.simulation.engine import SimulationParameters
from src.simulation.monte_carlo_engine import MonteCarloSimulator, StochasticParameters

logger = logging.getLogger(__name__)


class MonteCarloService:
    def __init__(self, db: Session):
        self.db = db

    def create_scenario(
        self,
        name: str,
        session_id: int,
        grid_definition: List[Dict[str, Any]],
        description: Optional[str] = None,
        base_parameters: Optional[Dict[str, Any]] = None,
        stochastic_parameters: Optional[Dict[str, Any]] = None,
        num_simulations: int = 100,
        seed: Optional[int] = None,
    ) -> MonteCarloScenario:
        session_obj = self.db.query(RaceSession).filter(RaceSession.id == session_id).first()
        if not session_obj:
            raise ValueError(f"Session {session_id} not found")

        scenario = MonteCarloScenario(
            name=name,
            description=description,
            session_id=session_id,
            grid_definition=grid_definition,
            base_parameters=base_parameters or {},
            stochastic_parameters=stochastic_parameters or {},
            num_simulations=num_simulations,
            seed=seed,
            source="monte_carlo_builder",
            source_id=f"mc_{session_id}_{name.lower().replace(' ', '_')}"
        )
        self.db.add(scenario)
        self.db.commit()
        self.db.refresh(scenario)
        return scenario

    def create_job(self, scenario_id: int) -> MonteCarloJob:
        scenario = self.db.query(MonteCarloScenario).filter(MonteCarloScenario.id == scenario_id).first()
        if not scenario:
            raise ValueError(f"Monte Carlo Scenario {scenario_id} not found")
            
        job = MonteCarloJob(
            scenario_id=scenario_id,
            status="QUEUED",
            progress_percent=0.0,
            source="monte_carlo_engine",
            source_id=f"mc_job_{scenario_id}"
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_job(self, job_id: int) -> Optional[MonteCarloJob]:
        return self.db.query(MonteCarloJob).filter(MonteCarloJob.id == job_id).first()


def run_monte_carlo_job_sync(job_id: int):
    """
    Executes the Monte Carlo job synchronously.
    Intended to be run in a FastAPI BackgroundTask thread.
    """
    # Create an isolated DB session for the background thread
    db = SessionLocal()
    try:
        job = db.query(MonteCarloJob).filter(MonteCarloJob.id == job_id).first()
        if not job:
            logger.error(f"Monte Carlo Job {job_id} not found in background task.")
            return

        scenario = job.scenario
        
        # Mark as running
        job.status = "RUNNING"
        db.commit()

        # Parse Parameters
        s_dict = scenario.stochastic_parameters or {}
        stochastic_params = StochasticParameters(
            lap_time_std_dev=s_dict.get("lap_time_std_dev", 0.3),
            pit_stop_std_dev=s_dict.get("pit_stop_std_dev", 0.8),
            tyre_deg_std_dev_multiplier=s_dict.get("tyre_deg_std_dev_multiplier", 0.15),
            failure_probability=s_dict.get("failure_probability", 0.005)
        )
        
        b_dict = scenario.base_parameters or {}
        
        # Determine max grid size and compounds from Championship config
        from src.models.core import Championship, Season
        from src.models.event import Session as RaceSession
        
        champ_config = {}
        race_session = db.query(RaceSession).filter(RaceSession.id == scenario.session_id).first()
        if race_session and race_session.race:
            race = race_session.race
            season = db.query(Season).filter(Season.id == race.season_id).first()
            if season and season.championship_id:
                champ = db.query(Championship).filter(Championship.id == season.championship_id).first()
                if champ and champ.configuration:
                    champ_config = champ.configuration
                    
        max_grid_size = champ_config.get("max_grid_size", 20)
        compounds_config = champ_config.get("compounds", None)

        base_params = SimulationParameters(
            pit_lane_loss_green=float(b_dict.get("pit_lane_loss_green", 21.5)),
            pit_lane_loss_vsc=float(b_dict.get("pit_lane_loss_vsc", 12.0)),
            fuel_burn_per_lap=float(b_dict.get("fuel_burn_per_lap", 0.035)),
            traffic_penalty_per_lap=float(b_dict.get("traffic_penalty_per_lap", 0.55)),
            max_grid_size=max_grid_size,
            compounds_config=compounds_config,
        )

        laps_count = db.query(func.max(Lap.lap_number)).filter(
            Lap.session_id == scenario.session_id
        ).scalar() or 52

        simulator = MonteCarloSimulator(stochastic_params, seed=scenario.seed)
        
        results = simulator.run_monte_carlo(
            num_simulations=scenario.num_simulations,
            grid_definition=scenario.grid_definition,
            base_params=base_params,
            total_race_laps=laps_count
        )
        
        # Save results
        job.status = "COMPLETED"
        job.progress_percent = 100.0
        job.statistical_results = results
        db.commit()
        
    except Exception as e:
        logger.exception(f"Monte Carlo Job {job_id} failed: {e}")
        db.rollback()
        job = db.query(MonteCarloJob).filter(MonteCarloJob.id == job_id).first()
        if job:
            job.status = "FAILED"
            job.error_message = str(e)
            db.commit()
    finally:
        db.close()
