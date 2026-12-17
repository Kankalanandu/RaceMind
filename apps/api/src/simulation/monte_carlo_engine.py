import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.simulation.engine import CompoundPhysics, SimulationParameters


@dataclass
class StochasticParameters:
    lap_time_std_dev: float = 0.3
    pit_stop_std_dev: float = 0.8
    tyre_deg_std_dev_multiplier: float = 0.15  # 15% variation around degradation
    failure_probability: float = 0.005  # 0.5% chance of DNF per race per car


class MonteCarloSimulator:
    """
    Executes a multi-car probabilistic Monte Carlo simulation using the baseline physics engine.
    Applies Gaussian noise to lap times, pit stops, and degradation curves.
    """

    def __init__(self, stochastic_params: StochasticParameters, seed: Optional[int] = None):
        self.stochastic_params = stochastic_params
        self.seed = seed
        self.random = random.Random(seed) if seed is not None else random.Random()

    def _apply_noise_to_lap(self, base_lap_time: float) -> float:
        if self.stochastic_params.lap_time_std_dev <= 0.0:
            return base_lap_time
        return self.random.gauss(base_lap_time, self.stochastic_params.lap_time_std_dev)

    def _apply_noise_to_pit_loss(self, base_pit_loss: float) -> float:
        if base_pit_loss <= 0.0 or self.stochastic_params.pit_stop_std_dev <= 0.0:
            return base_pit_loss
        return max(0.0, self.random.gauss(base_pit_loss, self.stochastic_params.pit_stop_std_dev))

    def _apply_noise_to_degradation(self, base_deg: float) -> float:
        if self.stochastic_params.tyre_deg_std_dev_multiplier <= 0.0:
            return base_deg
        multiplier = max(0.5, self.random.gauss(1.0, self.stochastic_params.tyre_deg_std_dev_multiplier))
        return base_deg * multiplier

    def simulate_grid_race(
        self,
        grid_definition: List[Dict[str, Any]],
        base_params: SimulationParameters,
        total_race_laps: int
    ) -> List[Dict[str, Any]]:
        """
        Executes a single simulation for the entire grid.
        Returns a list of driver result summaries for this iteration.
        """
        grid_results = []
        for driver_data in grid_definition:
            driver_id = driver_data["driver_id"]
            base_clean_air_pace = driver_data["base_clean_air_pace"]
            stints = driver_data.get("base_strategy", [])

            # Check for mechanical/driver failure (DNF)
            if self.stochastic_params.failure_probability > 0.0 and self.random.random() < self.stochastic_params.failure_probability:
                grid_results.append({
                    "driver_id": driver_id,
                    "total_time": float('inf'),
                    "dnf": True
                })
                continue

            cumulative_time = 0.0
            
            for stint in stints:
                compound = stint.get("compound", "MEDIUM")
                lap_start = stint.get("lap_start", 1)
                lap_end = min(stint.get("lap_end", total_race_laps), total_race_laps)
                initial_tyre_age = stint.get("tyre_age_at_start", 0)

                for lap_idx, lap_num in enumerate(range(lap_start, lap_end + 1)):
                    tyre_age = initial_tyre_age + lap_idx + 1
                    
                    # Base pace + stochastic noise
                    lap_time = self._apply_noise_to_lap(base_clean_air_pace)
                    
                    # Compound offset
                    lap_time += CompoundPhysics.get_offset(compound, base_params.compounds_config)

                    # Stochastic Tyre degradation
                    base_deg = CompoundPhysics.calculate_lap_degradation(compound, tyre_age, base_params.compounds_config)
                    deg_penalty = self._apply_noise_to_degradation(base_deg)
                    lap_time += deg_penalty

                    # Fuel burn
                    fuel_advantage = base_params.fuel_burn_per_lap * lap_num
                    lap_time -= fuel_advantage

                    # Pit stop loss + stochastic noise
                    if lap_num == lap_start and lap_start > 1:
                        pit_loss = self._apply_noise_to_pit_loss(base_params.pit_lane_loss_green)
                        lap_time += pit_loss

                    cumulative_time += lap_time

            grid_results.append({
                "driver_id": driver_id,
                "total_time": round(cumulative_time, 3),
                "dnf": False
            })

        # Calculate positions based on total time
        # Sort by dnf (False first), then total_time
        grid_results.sort(key=lambda x: (x["dnf"], x["total_time"]))
        
        for pos, result in enumerate(grid_results, start=1):
            result["position"] = 20 if result["dnf"] else pos

        return grid_results

    def run_monte_carlo(
        self,
        num_simulations: int,
        grid_definition: List[Dict[str, Any]],
        base_params: SimulationParameters,
        total_race_laps: int
    ) -> Dict[str, Any]:
        """
        Runs N iterations of the race and aggregates statistical distributions.
        """
        aggregated = {
            d["driver_id"]: {
                "finishes": [],
                "total_times": [],
                "dnfs": 0
            }
            for d in grid_definition
        }

        for _ in range(num_simulations):
            iteration_results = self.simulate_grid_race(grid_definition, base_params, total_race_laps)
            for res in iteration_results:
                d_id = res["driver_id"]
                if res["dnf"]:
                    aggregated[d_id]["dnfs"] += 1
                else:
                    aggregated[d_id]["finishes"].append(res["position"])
                    aggregated[d_id]["total_times"].append(res["total_time"])

        # Compile statistics
        final_stats = {}
        for d_id, data in aggregated.items():
            finishes = data["finishes"]
            times = data["total_times"]
            
            if not finishes:
                mean_pos = 20.0
                mean_time = 0.0
            else:
                mean_pos = sum(finishes) / len(finishes)
                mean_time = sum(times) / len(times)
                
            pos_dist = {}
            for p in finishes:
                pos_dist[str(p)] = pos_dist.get(str(p), 0) + 1
            if data["dnfs"] > 0:
                pos_dist["DNF"] = data["dnfs"]

            final_stats[str(d_id)] = {
                "mean_position": round(mean_pos, 2),
                "mean_total_time": round(mean_time, 3),
                "position_distribution": pos_dist,
                "dnf_count": data["dnfs"]
            }

        return final_stats
