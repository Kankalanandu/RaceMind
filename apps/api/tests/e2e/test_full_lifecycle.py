"""
Phase 10 End-to-End System Test — Full Platform Lifecycle & Architectural Integrity Verification.

Validates the complete vertical integration:
Canonical Race Data -> Strategy Timeline -> Telemetry Analytics -> ML Predictions -> Counterfactual Simulation
"""
import datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.models.core import Circuit, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.telemetry import Lap, PitStop, Stint, TelemetryRecord


def test_full_platform_lifecycle_and_invariants(client: TestClient, db_session: Session):
    # 1. DATA SEEDING (Observed Ground Truth)
    season = Season(year=2024, source="e2e", source_id="2024_E2E")
    circuit = Circuit(name="Interlagos", source="e2e", source_id="INT_E2E")
    db_session.add_all([season, circuit])
    db_session.flush()

    race = Race(
        season_id=season.id,
        circuit_id=circuit.id,
        name="Sao Paulo GP",
        round_number=21,
        date=datetime.date(2024, 11, 3),
        source="e2e",
        source_id="R21_E2E",
    )
    db_session.add(race)
    db_session.flush()

    session = RaceSession(race_id=race.id, name="Race", source="e2e", source_id="S21_E2E")
    driver = Driver(code="NOR", first_name="Lando", last_name="Norris", source="e2e", source_id="4_E2E")
    db_session.add_all([session, driver])
    db_session.flush()

    # Add 25 observed laps
    for i in range(1, 26):
        db_session.add(Lap(
            session_id=session.id,
            driver_id=driver.id,
            lap_number=i,
            lap_duration=73.5 + (i * 0.04),
            sector_1_duration=22.1,
            sector_2_duration=31.2,
            sector_3_duration=20.2 + (i * 0.04),
            is_pit_out_lap=(i == 18),
            source="e2e",
            source_id=f"NOR_L{i}",
        ))

    # Add Stints & Pit Stop
    db_session.add(Stint(session_id=session.id, driver_id=driver.id, stint_number=1, compound="MEDIUM", lap_start=1, lap_end=17, source="e2e", source_id="ST1"))
    db_session.add(Stint(session_id=session.id, driver_id=driver.id, stint_number=2, compound="HARD", lap_start=18, lap_end=52, source="e2e", source_id="ST2"))
    db_session.add(PitStop(session_id=session.id, driver_id=driver.id, lap_number=17, pit_duration=2.4, lane_duration=21.8, source="e2e", source_id="P1"))

    # Add Telemetry
    base_ts = datetime.datetime(2024, 11, 3, 17, 0, 0, tzinfo=datetime.timezone.utc)
    for i in range(100):
        db_session.add(TelemetryRecord(
            session_id=session.id,
            driver_id=driver.id,
            timestamp=base_ts + datetime.timedelta(milliseconds=i * 100),
            speed=280 + (i % 50),
            throttle=80,
            brake=1 if i % 10 == 0 else 0,
            rpm=11800,
            gear=7,
            drs=0,
            source="e2e",
        ))
    db_session.commit()

    # 2. VERIFY OBSERVED TELEMETRY & STRATEGY APIS
    laps_res = client.get(f"/api/v1/telemetry/sessions/{session.id}/laps")
    assert laps_res.status_code == 200
    assert len(laps_res.json()) == 25

    timeline_res = client.get(f"/api/v1/strategy/sessions/{session.id}/drivers/{driver.id}/timeline")
    assert timeline_res.status_code == 200
    timeline = timeline_res.json()
    assert timeline["total_laps"] == 25
    assert timeline["total_pit_stops"] == 1
    assert timeline["total_stints"] == 2

    # 3. VERIFY ML FEATURE EXTRACTION & PREDICTIONS
    pred_gen_res = client.post(f"/api/v1/predictions/sessions/{session.id}/generate")
    assert pred_gen_res.status_code == 200
    pred_summary = pred_gen_res.json()
    assert len(pred_summary["predictions"]) >= 1
    assert "disclaimer" in pred_summary
    nor_pred = next(p for p in pred_summary["predictions"] if p["driver_id"] == driver.id)
    assert 1 <= nor_pred["predicted_position"] <= 20
    assert len(nor_pred["key_factors"]) > 0

    # 4. VERIFY COUNTERFACTUAL SIMULATION SANDBOX
    presets_res = client.get(f"/api/v1/simulations/sessions/{session.id}/drivers/{driver.id}/presets")
    assert presets_res.status_code == 200
    presets = presets_res.json()
    assert len(presets) >= 1

    # Run Undercut Simulation
    undercut = presets[0]
    create_sim_res = client.post("/api/v1/simulations/scenarios", json={
        "name": "E2E Undercut Test",
        "description": undercut["description"],
        "session_id": session.id,
        "driver_id": driver.id,
        "base_strategy": undercut["base_strategy"],
        "counterfactual_strategy": undercut["counterfactual_strategy"],
        "parameters": undercut["parameters"],
    })
    assert create_sim_res.status_code == 200
    scenario_id = create_sim_res.json()["id"]

    run_sim_res = client.post(f"/api/v1/simulations/scenarios/{scenario_id}/run")
    assert run_sim_res.status_code == 200
    sim_result = run_sim_res.json()
    assert "delta_to_baseline" in sim_result
    assert "outcome_verdict" in sim_result
    assert "disclaimer" in sim_result
    assert len(sim_result["lap_by_lap_projection"]) > 0

    # 5. VERIFY SEMANTIC INTEGRITY (Invariants)
    # The simulation must NOT have modified the observed Laps or Stints
    laps_check = client.get(f"/api/v1/telemetry/sessions/{session.id}/laps")
    assert len(laps_check.json()) == 25  # Untouched!
