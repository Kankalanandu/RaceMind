"""
Phase 9 Tests — Simulation Engine, Counterfactual Strategy Sandbox, and Physics Delta Projections.
"""
import datetime

from sqlalchemy.orm import Session

from src.models.core import Circuit, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.telemetry import Lap, Stint
from src.simulation.engine import (
    CompoundPhysics,
    CounterfactualSimulator,
    SimulationParameters,
)
from src.simulation.service import SimulationService


def _seed_simulation_data(db_session: Session):
    season = Season(year=2024, source="test", source_id="2024_SIM")
    circuit = Circuit(name="Suzuka", source="test", source_id="SUZ")
    db_session.add_all([season, circuit])
    db_session.flush()

    race = Race(
        season_id=season.id,
        circuit_id=circuit.id,
        name="Japanese GP",
        round_number=4,
        date=datetime.date(2024, 4, 7),
        source="test",
        source_id="R4_SIM",
    )
    db_session.add(race)
    db_session.flush()

    session = RaceSession(race_id=race.id, name="Race", source="test", source_id="S4_SIM")
    driver = Driver(code="PIA", first_name="Oscar", last_name="Piastri", source="test", source_id="81")
    db_session.add_all([session, driver])
    db_session.flush()

    # Add 25 baseline laps
    for i in range(1, 26):
        db_session.add(Lap(
            session_id=session.id,
            driver_id=driver.id,
            lap_number=i,
            lap_duration=91.0 + (i * 0.05),
            is_pit_out_lap=False,
            source="test",
            source_id=f"PIA_L{i}",
        ))

    # Add 2 stints
    db_session.add(Stint(
        session_id=session.id,
        driver_id=driver.id,
        stint_number=1,
        compound="MEDIUM",
        lap_start=1,
        lap_end=20,
        source="test",
        source_id="PIA_ST1",
    ))
    db_session.add(Stint(
        session_id=session.id,
        driver_id=driver.id,
        stint_number=2,
        compound="HARD",
        lap_start=21,
        lap_end=52,
        source="test",
        source_id="PIA_ST2",
    ))

    db_session.commit()
    return season, circuit, race, session, driver


# ---- 1. PHYSICS ENGINE TESTS ----

def test_compound_physics_offsets_and_deg():
    # Offset ordering: SOFT is faster than MEDIUM, which is faster than HARD
    assert CompoundPhysics.DEFAULT_OFFSETS["SOFT"] < CompoundPhysics.DEFAULT_OFFSETS["MEDIUM"] < CompoundPhysics.DEFAULT_OFFSETS["HARD"]

    # Linear degradation below cliff
    soft_deg_10 = CompoundPhysics.calculate_lap_degradation("SOFT", 10)
    soft_deg_15 = CompoundPhysics.calculate_lap_degradation("SOFT", 15)
    assert soft_deg_15 > soft_deg_10

    # Non-linear degradation beyond cliff (cliff at lap 20 for SOFT)
    soft_deg_20 = CompoundPhysics.calculate_lap_degradation("SOFT", 20)
    soft_deg_26 = CompoundPhysics.calculate_lap_degradation("SOFT", 26)
    # Rate of wear accelerates significantly after cliff
    slope_pre_cliff = (soft_deg_20 - soft_deg_10) / 10
    slope_post_cliff = (soft_deg_26 - soft_deg_20) / 6
    assert slope_post_cliff > (slope_pre_cliff * 2.0)


def test_simulate_strategy_fuel_and_pit_loss():
    sim = CounterfactualSimulator(SimulationParameters(pit_lane_loss_green=20.0, fuel_burn_per_lap=0.04))
    stints = [
        {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 15},
        {"stint_number": 2, "compound": "HARD", "lap_start": 16, "lap_end": 30},
    ]

    laps = sim.simulate_strategy(stints, base_clean_air_pace=90.0, total_race_laps=30)
    assert len(laps) == 30

    # Pit lap (lap 16) should include pit_lane_loss
    lap_15 = laps[14]
    lap_16 = laps[15]
    assert lap_16["pit_loss"] == 20.0
    assert lap_16["lap_time"] > lap_15["lap_time"] + 15.0


def test_vsc_discounted_pit_loss():
    params = SimulationParameters(pit_lane_loss_green=22.0, pit_lane_loss_vsc=12.0)
    sim = CounterfactualSimulator(params)

    stints = [
        {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 10},
        {"stint_number": 2, "compound": "HARD", "lap_start": 11, "lap_end": 20},
    ]

    # Green flag pit
    green_laps = sim.simulate_strategy(stints, base_clean_air_pace=90.0, total_race_laps=20, vsc_sc_laps=[])
    # VSC pit on lap 11
    vsc_laps = sim.simulate_strategy(stints, base_clean_air_pace=90.0, total_race_laps=20, vsc_sc_laps=[11])

    assert green_laps[10]["pit_loss"] == 22.0
    assert vsc_laps[10]["pit_loss"] == 12.0


# ---- 2. COUNTERFACTUAL COMPARISON TESTS ----

def test_undercut_strategy_comparison():
    sim = CounterfactualSimulator()
    # Baseline: 1-stop with late pit at lap 25
    base_stints = [
        {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 24},
        {"stint_number": 2, "compound": "HARD", "lap_start": 25, "lap_end": 50},
    ]
    # Counterfactual: Undercut by pitting at lap 18 on fresh Hards
    counterfactual_stints = [
        {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 17},
        {"stint_number": 2, "compound": "HARD", "lap_start": 18, "lap_end": 50},
    ]

    res = sim.compare_strategies(
        base_stints=base_stints,
        counterfactual_stints=counterfactual_stints,
        base_clean_air_pace=90.0,
        total_race_laps=50,
        base_position=5,
    )

    assert "delta_to_baseline" in res
    assert "outcome_verdict" in res
    assert len(res["lap_by_lap_projection"]) == 50
    # In lap-by-lap, the delta should reflect the earlier pit followed by pace gains
    first_pit_delta = res["lap_by_lap_projection"][17]["cumulative_delta"]
    assert first_pit_delta > 0  # Incurred pit loss earlier


# ---- 3. SIMULATION SERVICE & PRESETS TESTS ----

def test_simulation_service_presets_and_execution(db_session):
    _, _, _, session, driver = _seed_simulation_data(db_session)
    service = SimulationService(db_session)

    # Test Presets
    presets = service.get_session_presets(session.id, driver.id)
    assert len(presets) == 3
    preset_ids = [p["id"] for p in presets]
    assert "preset_undercut" in preset_ids
    assert "preset_vsc_window" in preset_ids
    assert "preset_2_stop_sprint" in preset_ids

    # Create scenario from preset
    undercut = presets[0]
    scenario = service.create_scenario(
        name=undercut["name"],
        session_id=session.id,
        driver_id=driver.id,
        base_strategy=undercut["base_strategy"],
        counterfactual_strategy=undercut["counterfactual_strategy"],
        description=undercut["description"],
        parameters=undercut["parameters"],
    )
    assert scenario.id is not None
    assert scenario.name == undercut["name"]

    # Run scenario
    result = service.run_scenario(scenario.id)
    assert result.scenario_id == scenario.id
    assert result.simulated_total_time > 0
    assert result.outcome_verdict is not None
    assert len(result.lap_by_lap_projection) > 0


# ---- 4. REST API TESTS ----

def test_simulation_api_endpoints(client, db_session):
    _, _, _, session, driver = _seed_simulation_data(db_session)

    # 1. Get presets
    presets_res = client.get(f"/api/v1/simulations/sessions/{session.id}/drivers/{driver.id}/presets")
    assert presets_res.status_code == 200
    presets = presets_res.json()
    assert len(presets) >= 3

    # 2. Create scenario
    p = presets[0]
    create_res = client.post("/api/v1/simulations/scenarios", json={
        "name": p["name"],
        "description": p["description"],
        "session_id": session.id,
        "driver_id": driver.id,
        "base_strategy": p["base_strategy"],
        "counterfactual_strategy": p["counterfactual_strategy"],
        "parameters": p["parameters"],
    })
    assert create_res.status_code == 200
    scenario_data = create_res.json()
    scenario_id = scenario_data["id"]

    # 3. Get scenario
    get_res = client.get(f"/api/v1/simulations/scenarios/{scenario_id}")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == p["name"]

    # 4. Run scenario
    run_res = client.post(f"/api/v1/simulations/scenarios/{scenario_id}/run")
    assert run_res.status_code == 200
    res_data = run_res.json()
    assert "delta_to_baseline" in res_data
    assert "disclaimer" in res_data
    assert len(res_data["lap_by_lap_projection"]) > 0

    # 5. Get results
    results_res = client.get(f"/api/v1/simulations/scenarios/{scenario_id}/results")
    assert results_res.status_code == 200
    assert results_res.json()["outcome_verdict"] == res_data["outcome_verdict"]
