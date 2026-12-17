"""
Simulation Physics Engine for RaceMind.

Calculates deterministic lap-by-lap counterfactual race projections:
- Compound pace offsets (Soft / Medium / Hard)
- Non-linear thermal & mechanical tyre degradation curves
- Fuel burn-off lap time acceleration
- Green Flag vs VSC / SC pit lane time loss deltas
- Traffic & dirty air penalties
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class SimulationParameters:
    pit_lane_loss_green: float = 21.5
    pit_lane_loss_vsc: float = 12.0
    pit_lane_loss_sc: float = 10.5
    fuel_burn_per_lap: float = 0.035
    traffic_penalty_per_lap: float = 0.55
    weather_multiplier: float = 1.0
    max_grid_size: int = 20
    compounds_config: Optional[Dict[str, Dict[str, float]]] = None


class CompoundPhysics:
    # Default F1 Pace offset relative to MEDIUM (0.0s)
    DEFAULT_OFFSETS = {
        "SOFT": -0.65,
        "MEDIUM": 0.0,
        "HARD": 0.60,
        "INTERMEDIATE": 3.50,
        "WET": 8.00,
        "UNKNOWN": 0.0,
    }

    # Default F1 Linear degradation slope per lap (seconds/lap)
    DEFAULT_DEG_RATES = {
        "SOFT": 0.085,
        "MEDIUM": 0.045,
        "HARD": 0.022,
        "INTERMEDIATE": 0.070,
        "WET": 0.050,
        "UNKNOWN": 0.045,
    }

    # Default F1 Lap threshold after which thermal degradation accelerates non-linearly
    DEFAULT_CLIFF_THRESHOLDS = {
        "SOFT": 20,
        "MEDIUM": 32,
        "HARD": 48,
        "INTERMEDIATE": 28,
        "WET": 25,
        "UNKNOWN": 30,
    }

    @classmethod
    def get_offset(cls, compound: str, config: Optional[Dict[str, Dict[str, float]]] = None) -> float:
        comp = compound.upper() if compound else "UNKNOWN"
        if config and comp in config and "offset" in config[comp]:
            return config[comp]["offset"]
        return cls.DEFAULT_OFFSETS.get(comp, 0.0)

    @classmethod
    def calculate_lap_degradation(cls, compound: str, tyre_age: int, config: Optional[Dict[str, Dict[str, float]]] = None) -> float:
        comp = compound.upper() if compound else "UNKNOWN"
        
        if config and comp in config:
            base_rate = config[comp].get("deg_rate", 0.045)
            cliff = config[comp].get("cliff_threshold", 30)
        else:
            base_rate = cls.DEFAULT_DEG_RATES.get(comp, 0.045)
            cliff = cls.DEFAULT_CLIFF_THRESHOLDS.get(comp, 30)

        if tyre_age <= cliff:
            # Linear wear phase
            return base_rate * tyre_age
        else:
            # Exponential cliff phase
            excess_laps = tyre_age - cliff
            return (base_rate * cliff) + (base_rate * excess_laps * 2.5) + (0.12 * (excess_laps ** 1.3))


class CounterfactualSimulator:
    """Executes deterministic counterfactual strategy evaluations against baseline strategies."""

    def __init__(self, params: Optional[SimulationParameters] = None):
        self.params = params or SimulationParameters()

    def simulate_strategy(
        self,
        stints: List[Dict[str, Any]],
        base_clean_air_pace: float,
        total_race_laps: int,
        vsc_sc_laps: Optional[List[int]] = None,
        traffic_laps: Optional[List[int]] = None
    ) -> List[Dict[str, Any]]:
        vsc_sc_set = set(vsc_sc_laps or [])
        traffic_set = set(traffic_laps or [])
        simulated_laps: List[Dict[str, Any]] = []

        cumulative_time = 0.0

        for stint in stints:
            compound = stint.get("compound", "MEDIUM")
            lap_start = stint.get("lap_start", 1)
            lap_end = min(stint.get("lap_end", total_race_laps), total_race_laps)
            initial_tyre_age = stint.get("tyre_age_at_start", 0)

            for lap_idx, lap_num in enumerate(range(lap_start, lap_end + 1)):
                tyre_age = initial_tyre_age + lap_idx + 1

                # 1. Base clean air pace
                lap_time = base_clean_air_pace

                # 2. Compound offset
                compound_offset = CompoundPhysics.get_offset(compound, self.params.compounds_config)
                lap_time += compound_offset

                # 3. Tyre degradation
                deg_penalty = CompoundPhysics.calculate_lap_degradation(compound, tyre_age, self.params.compounds_config)
                lap_time += deg_penalty

                # 4. Fuel burn-off advantage (car gets lighter every lap)
                fuel_advantage = self.params.fuel_burn_per_lap * lap_num
                lap_time -= fuel_advantage

                # 5. Pit stop time loss (incurred on the in-lap / transition lap)
                pit_loss = 0.0
                is_pit_lap = (lap_num == lap_start and lap_start > 1)
                track_status = "GREEN"

                if lap_num in vsc_sc_set:
                    track_status = "VSC"
                    # During VSC on-track cars are limited by delta (~ +15.0s delta)
                    lap_time += 15.0

                if is_pit_lap:
                    if track_status == "VSC":
                        pit_loss = self.params.pit_lane_loss_vsc
                    else:
                        pit_loss = self.params.pit_lane_loss_green
                    lap_time += pit_loss

                # 6. Traffic penalty
                if lap_num in traffic_set and track_status == "GREEN":
                    lap_time += self.params.traffic_penalty_per_lap

                cumulative_time += lap_time

                simulated_laps.append({
                    "lap_number": lap_num,
                    "compound": compound,
                    "tyre_age": tyre_age,
                    "lap_time": round(lap_time, 3),
                    "pit_loss": round(pit_loss, 3),
                    "cumulative_time": round(cumulative_time, 3),
                    "track_status": track_status,
                })

        return simulated_laps

    def compare_strategies(
        self,
        base_stints: List[Dict[str, Any]],
        counterfactual_stints: List[Dict[str, Any]],
        base_clean_air_pace: float,
        total_race_laps: int,
        base_position: int = 4,
        vsc_sc_laps: Optional[List[int]] = None,
        counterfactual_traffic_laps: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """
        Executes full comparative simulation between baseline and counterfactual strategies.
        """
        # Run baseline simulation
        base_laps = self.simulate_strategy(
            base_stints,
            base_clean_air_pace,
            total_race_laps,
            vsc_sc_laps=vsc_sc_laps
        )
        base_total_time = base_laps[-1]["cumulative_time"] if base_laps else 0.0

        # Run counterfactual simulation
        sim_laps = self.simulate_strategy(
            counterfactual_stints,
            base_clean_air_pace,
            total_race_laps,
            vsc_sc_laps=vsc_sc_laps,
            traffic_laps=counterfactual_traffic_laps
        )
        sim_total_time = sim_laps[-1]["cumulative_time"] if sim_laps else 0.0

        # Net Delta (negative = counterfactual is faster)
        net_delta = round(sim_total_time - base_total_time, 3)

        # Build merged lap projection with cumulative delta
        combined_projection = []
        for i, s_lap in enumerate(sim_laps):
            b_lap = base_laps[i] if i < len(base_laps) else s_lap
            cum_delta = round(s_lap["cumulative_time"] - b_lap["cumulative_time"], 3)
            combined_projection.append({
                "lap_number": s_lap["lap_number"],
                "sim_compound": s_lap["compound"],
                "base_compound": b_lap["compound"],
                "sim_lap_time": s_lap["lap_time"],
                "base_lap_time": b_lap["lap_time"],
                "cumulative_delta": cum_delta,
                "track_status": s_lap["track_status"],
            })

        # Calculate position change estimate (approx 2.0s per position around P4)
        pos_shift = 0
        if net_delta <= -4.0:
            pos_shift = 2
        elif net_delta <= -1.2:
            pos_shift = 1
        elif net_delta >= 4.0:
            pos_shift = -2
        elif net_delta >= 1.2:
            pos_shift = -1

        simulated_finish_pos = max(1, min(self.params.max_grid_size, base_position - pos_shift))
        position_delta = base_position - simulated_finish_pos

        # Categorical verdict & summary
        vsc_set = set(vsc_sc_laps or [])
        first_sim_pit = next((s["lap_start"] for s in counterfactual_stints if s.get("lap_start", 1) > 1), None)
        first_base_pit = next((s["lap_start"] for s in base_stints if s.get("lap_start", 1) > 1), None)

        if first_sim_pit and first_sim_pit in vsc_set and net_delta < -2.0:
            verdict = "FASTER_VSC_OPPORTUNITY"
            summary = (
                f"Counterfactual VSC pit stop on Lap {first_sim_pit} saves {abs(net_delta):.1f}s net race time "
                f"due to the discounted pit lane transit delta under neutralization."
            )
        elif first_sim_pit and first_base_pit and first_sim_pit < first_base_pit and net_delta < -1.0:
            verdict = "FASTER_UNDERCUT"
            summary = (
                f"Undercut on Lap {first_sim_pit} ({first_base_pit - first_sim_pit} laps earlier than baseline) "
                f"yields a {abs(net_delta):.1f}s net time advantage on fresh tyres, gaining projected {position_delta} position(s)."
            )
        elif net_delta < -1.0:
            verdict = "FASTER_TIRE_ADVANTAGE"
            summary = (
                f"Counterfactual compound strategy yields a {abs(net_delta):.1f}s race time advantage "
                f"by avoiding high thermal degradation in the final stint."
            )
        elif net_delta > 3.0:
            verdict = "SLOWER_DEGRADATION_CLIFF"
            summary = (
                f"Counterfactual strategy loses {net_delta:.1f}s due to extending stints beyond the compound thermal cliff "
                f"or incurring an extra green-flag pit lane transit loss."
            )
        else:
            verdict = "NEUTRAL"
            summary = f"Counterfactual strategy finishes within {abs(net_delta):.1f}s of baseline. Strategic delta is neutral."

        return {
            "simulated_total_time": sim_total_time,
            "delta_to_baseline": net_delta,
            "simulated_finish_position": simulated_finish_pos,
            "position_delta": position_delta,
            "outcome_verdict": verdict,
            "lap_by_lap_projection": combined_projection,
            "summary": summary,
        }
