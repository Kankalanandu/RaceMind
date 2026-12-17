"""
Simulation Service for RaceMind.

Coordinates:
- Scenario creation and validation
- Counterfactual simulation execution via CounterfactualSimulator
- Result persistence in `simulation_results` table
- Pre-configured strategic template presets
"""
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.result import RaceResult
from src.models.simulation import SimulationResult, SimulationScenario
from src.models.telemetry import Lap, Stint
from src.simulation.engine import CounterfactualSimulator, SimulationParameters


class SimulationService:
    def __init__(self, db: Session):
        self.db = db

    def create_scenario(
        self,
        name: str,
        session_id: int,
        driver_id: int,
        base_strategy: List[Dict[str, Any]],
        counterfactual_strategy: List[Dict[str, Any]],
        description: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> SimulationScenario:
        scenario = SimulationScenario(
            name=name,
            description=description,
            session_id=session_id,
            driver_id=driver_id,
            base_strategy=base_strategy,
            counterfactual_strategy=counterfactual_strategy,
            parameters=parameters or {},
            source="simulation_engine",
            source_id=f"sim_{session_id}_{driver_id}_{name.lower().replace(' ', '_')}",
        )
        self.db.add(scenario)
        self.db.commit()
        self.db.refresh(scenario)
        return scenario

    def get_scenario(self, scenario_id: int) -> Optional[SimulationScenario]:
        return self.db.query(SimulationScenario).filter(SimulationScenario.id == scenario_id).first()

    def run_scenario(self, scenario_id: int) -> SimulationResult:
        scenario = self.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Simulation scenario {scenario_id} not found")

        # Determine total race laps and base clean air pace
        laps_count = self.db.query(func.max(Lap.lap_number)).filter(
            Lap.session_id == scenario.session_id
        ).scalar() or 52

        mean_pace = self.db.query(func.avg(Lap.lap_duration)).filter(
            Lap.session_id == scenario.session_id,
            Lap.driver_id == scenario.driver_id,
            Lap.lap_duration.isnot(None),
            Lap.is_pit_out_lap.is_(False)
        ).scalar()

        base_clean_air_pace = float(mean_pace) if mean_pace and mean_pace > 0 else 89.5

        # Determine driver's baseline finishing position
        result = self.db.query(RaceResult.position).filter(
            RaceResult.session_id == scenario.session_id,
            RaceResult.driver_id == scenario.driver_id
        ).first()
        base_pos = result[0] if result and result[0] else 4

        # Determine max grid size from Championship config
        from src.models.core import Championship, Season
        from src.models.event import Session as RaceSession
        
        champ_config = {}
        race_session = self.db.query(RaceSession).filter(RaceSession.id == scenario.session_id).first()
        if race_session and race_session.race:
            race = race_session.race
            season = self.db.query(Season).filter(Season.id == race.season_id).first()
            if season and season.championship_id:
                champ = self.db.query(Championship).filter(Championship.id == season.championship_id).first()
                if champ and champ.configuration:
                    champ_config = champ.configuration
                    
        max_grid_size = champ_config.get("max_grid_size", 20)
        compounds_config = champ_config.get("compounds", None)

        # Extract parameters
        p_dict = scenario.parameters or {}
        params = SimulationParameters(
            pit_lane_loss_green=float(p_dict.get("pit_lane_loss_green", 21.5)),
            pit_lane_loss_vsc=float(p_dict.get("pit_lane_loss_vsc", 12.0)),
            fuel_burn_per_lap=float(p_dict.get("fuel_burn_per_lap", 0.035)),
            traffic_penalty_per_lap=float(p_dict.get("traffic_penalty_per_lap", 0.55)),
            max_grid_size=max_grid_size,
            compounds_config=compounds_config,
        )

        vsc_sc_laps = p_dict.get("vsc_sc_laps", [])
        traffic_laps = p_dict.get("traffic_laps", [])

        # Execute simulation
        simulator = CounterfactualSimulator(params)
        res_data = simulator.compare_strategies(
            base_stints=scenario.base_strategy,
            counterfactual_stints=scenario.counterfactual_strategy,
            base_clean_air_pace=base_clean_air_pace,
            total_race_laps=laps_count,
            base_position=base_pos,
            vsc_sc_laps=vsc_sc_laps,
            counterfactual_traffic_laps=traffic_laps,
        )

        # Upsert result
        sim_result = self.db.query(SimulationResult).filter(
            SimulationResult.scenario_id == scenario_id
        ).first()

        if not sim_result:
            sim_result = SimulationResult(
                scenario_id=scenario_id,
                simulated_total_time=res_data["simulated_total_time"],
                delta_to_baseline=res_data["delta_to_baseline"],
                simulated_finish_position=res_data["simulated_finish_position"],
                position_delta=res_data["position_delta"],
                outcome_verdict=res_data["outcome_verdict"],
                lap_by_lap_projection=res_data["lap_by_lap_projection"],
                summary=res_data["summary"],
                source="simulation_engine",
                source_id=f"res_{scenario_id}",
            )
            self.db.add(sim_result)
        else:
            sim_result.simulated_total_time = res_data["simulated_total_time"]
            sim_result.delta_to_baseline = res_data["delta_to_baseline"]
            sim_result.simulated_finish_position = res_data["simulated_finish_position"]
            sim_result.position_delta = res_data["position_delta"]
            sim_result.outcome_verdict = res_data["outcome_verdict"]
            sim_result.lap_by_lap_projection = res_data["lap_by_lap_projection"]
            sim_result.summary = res_data["summary"]

        self.db.commit()
        self.db.refresh(sim_result)
        return sim_result

    def get_session_presets(self, session_id: int, driver_id: int) -> List[Dict[str, Any]]:
        """
        Returns ready-to-run template scenarios for rapid tactical evaluation.
        """
        # Discover baseline stints from DB if available, else default Medium -> Hard
        stints = self.db.query(Stint).filter(
            Stint.session_id == session_id,
            Stint.driver_id == driver_id
        ).all()

        if stints and len(stints) >= 2:
            base_stints = [
                {"stint_number": s.stint_number, "compound": s.compound or "MEDIUM", "lap_start": s.lap_start, "lap_end": s.lap_end}
                for s in stints
            ]
            pit_lap = stints[1].lap_start
        else:
            base_stints = [
                {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 24},
                {"stint_number": 2, "compound": "HARD", "lap_start": 25, "lap_end": 52},
            ]
            pit_lap = 25

        return [
            {
                "id": "preset_undercut",
                "name": "Aggressive 5-Lap Undercut",
                "description": f"Pit 5 laps earlier on Lap {max(10, pit_lap - 5)} onto fresh Hard compound to jump competitors via out-lap delta.",
                "base_strategy": base_stints,
                "counterfactual_strategy": [
                    {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": max(10, pit_lap - 5) - 1},
                    {"stint_number": 2, "compound": "HARD", "lap_start": max(10, pit_lap - 5), "lap_end": 52},
                ],
                "parameters": {"pit_lane_loss_green": 21.5},
            },
            {
                "id": "preset_vsc_window",
                "name": "Virtual Safety Car Discount Pit (Lap 22)",
                "description": "Simulates an unexpected VSC deployment on Lap 22; pitting under neutralization saves ~9.5s lane transit loss.",
                "base_strategy": base_stints,
                "counterfactual_strategy": [
                    {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 21},
                    {"stint_number": 2, "compound": "HARD", "lap_start": 22, "lap_end": 52},
                ],
                "parameters": {"vsc_sc_laps": [22, 23], "pit_lane_loss_vsc": 12.0},
            },
            {
                "id": "preset_2_stop_sprint",
                "name": "Aggressive 2-Stop Sprint (Medium-Hard-Soft)",
                "description": "Splits the race into three high-pace stints (Pit Laps 18 & 36), attacking competitors on old one-stop tyres.",
                "base_strategy": base_stints,
                "counterfactual_strategy": [
                    {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 17},
                    {"stint_number": 2, "compound": "HARD", "lap_start": 18, "lap_end": 35},
                    {"stint_number": 3, "compound": "SOFT", "lap_start": 36, "lap_end": 52},
                ],
                "parameters": {"pit_lane_loss_green": 21.5},
            }
        ]
