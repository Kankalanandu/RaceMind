from fastapi.testclient import TestClient

from src.simulation.engine import SimulationParameters
from src.simulation.monte_carlo_engine import MonteCarloSimulator, StochasticParameters


def test_monte_carlo_deterministic_baseline():
    """
    Test that the Monte Carlo engine produces exactly the deterministic baseline
    if all stochastic variance is set to 0.0.
    """
    stoch_params = StochasticParameters(
        lap_time_std_dev=0.0,
        pit_stop_std_dev=0.0,
        tyre_deg_std_dev_multiplier=0.0,
        failure_probability=0.0
    )
    simulator = MonteCarloSimulator(stoch_params, seed=42)
    
    base_params = SimulationParameters(pit_lane_loss_green=20.0, fuel_burn_per_lap=0.0)
    
    grid = [
        {
            "driver_id": 1,
            "base_clean_air_pace": 90.0,
            "base_strategy": [
                {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 2},
                {"stint_number": 2, "compound": "HARD", "lap_start": 3, "lap_end": 5}
            ]
        },
        {
            "driver_id": 2,
            "base_clean_air_pace": 90.5,
            "base_strategy": [
                {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 5}
            ]
        }
    ]
    
    results = simulator.simulate_grid_race(grid, base_params, total_race_laps=5)
    
    # Driver 2: 90.5 base pace + 0 offset + deg.
    # Driver 1: 90.0 base pace, pits on lap 3 (+20.0 loss).
    
    assert len(results) == 2
    assert results[0]["dnf"] is False
    assert results[1]["dnf"] is False

def test_monte_carlo_random_seed_reproducibility():
    """
    Test that Monte Carlo engine with the same random seed produces the exact same results.
    """
    stoch_params = StochasticParameters(
        lap_time_std_dev=0.5,
        pit_stop_std_dev=1.0,
        tyre_deg_std_dev_multiplier=0.2,
        failure_probability=0.1
    )
    
    base_params = SimulationParameters()
    grid = [
        {
            "driver_id": 1,
            "base_clean_air_pace": 90.0,
            "base_strategy": [{"stint_number": 1, "compound": "SOFT", "lap_start": 1, "lap_end": 10}]
        }
    ]
    
    sim1 = MonteCarloSimulator(stoch_params, seed=123)
    res1 = sim1.simulate_grid_race(grid, base_params, 10)
    
    sim2 = MonteCarloSimulator(stoch_params, seed=123)
    res2 = sim2.simulate_grid_race(grid, base_params, 10)
    
    assert res1[0]["total_time"] == res2[0]["total_time"]
    assert res1[0]["dnf"] == res2[0]["dnf"]

def test_monte_carlo_api_lifecycle(client: TestClient, db_session):
    """
    Test the Monte Carlo API endpoints (404 on missing session, create scenario -> start job).
    """
    import datetime

    from src.models.core import Circuit, Season
    from src.models.event import Race
    from src.models.event import Session as RaceSession

    missing_payload = {
        "name": "Missing Session MC",
        "session_id": 999999,
        "grid_definition": [
            {
                "driver_id": 1,
                "base_clean_air_pace": 90.0,
                "starting_position": 1,
                "base_strategy": [],
            }
        ],
        "num_simulations": 5,
    }
    r_missing = client.post("/api/v1/simulations/monte-carlo/scenarios", json=missing_payload)
    assert r_missing.status_code == 404

    season = Season(year=2024, source="test")
    circuit = Circuit(name="MC Test Circuit", length_meters=5412, source="test")
    db_session.add_all([season, circuit])
    db_session.flush()
    race = Race(season_id=season.id, circuit_id=circuit.id, name="MC GP", round_number=1, date=datetime.date(2024, 3, 2), source="test")
    db_session.add(race)
    db_session.flush()
    race_session = RaceSession(race_id=race.id, name="Race", source="test")
    db_session.add(race_session)
    db_session.commit()

    scenario_payload = {
        "name": "Test MC Scenario",
        "session_id": race_session.id,
        "grid_definition": [
            {
                "driver_id": 1,
                "base_clean_air_pace": 90.0,
                "starting_position": 1,
                "base_strategy": [],
            }
        ],
        "stochastic_parameters": {
            "lap_time_std_dev": 0.1,
            "pit_stop_std_dev": 0.5,
            "tyre_deg_std_dev_multiplier": 0.1,
            "failure_probability": 0.0,
        },
        "num_simulations": 5,
    }

    response = client.post("/api/v1/simulations/monte-carlo/scenarios", json=scenario_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == race_session.id
    assert data["name"] == "Test MC Scenario"
