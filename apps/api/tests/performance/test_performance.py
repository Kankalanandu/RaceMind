"""
Phase 10 Performance Tests — Latency Benchmarks, Telemetry Retrieval, and Physics Engine Throughput.
"""
import datetime
import time

from sqlalchemy.orm import Session

from src.ml.service import MLService
from src.models.core import Circuit, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.telemetry import Lap, Stint, TelemetryRecord
from src.simulation.engine import CounterfactualSimulator


def test_simulation_physics_throughput():
    """Verify that a complete 52-lap counterfactual race simulation executes in < 30ms."""
    sim = CounterfactualSimulator()
    base_stints = [
        {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 22},
        {"stint_number": 2, "compound": "HARD", "lap_start": 23, "lap_end": 52},
    ]
    counterfactual_stints = [
        {"stint_number": 1, "compound": "MEDIUM", "lap_start": 1, "lap_end": 17},
        {"stint_number": 2, "compound": "HARD", "lap_start": 18, "lap_end": 52},
    ]

    t0 = time.perf_counter()
    for _ in range(10):
        sim.compare_strategies(
            base_stints=base_stints,
            counterfactual_stints=counterfactual_stints,
            base_clean_air_pace=88.5,
            total_race_laps=52,
        )
    elapsed = (time.perf_counter() - t0) / 10

    # 52-lap simulation should run in sub-millisecond or few milliseconds
    assert elapsed < 0.030, f"Simulation too slow: {elapsed*1000:.2f}ms"


def test_telemetry_batch_retrieval_performance(db_session: Session):
    """Verify high-frequency telemetry query latency on indexed columns."""
    season = Season(year=2024, source="test", source_id="2024_PERF")
    circuit = Circuit(name="Monza", source="test", source_id="MON_PERF")
    db_session.add_all([season, circuit])
    db_session.flush()

    race = Race(season_id=season.id, circuit_id=circuit.id, name="Italian GP", round_number=14, date=datetime.date(2024, 9, 1), source="test", source_id="R_PERF")
    db_session.add(race)
    db_session.flush()

    session = RaceSession(race_id=race.id, name="Race", source="test", source_id="S_PERF")
    driver = Driver(code="HAM", first_name="Lewis", last_name="Hamilton", source="test", source_id="44_PERF")
    db_session.add_all([session, driver])
    db_session.flush()

    # Bulk insert 1000 telemetry points
    base_ts = datetime.datetime(2024, 9, 1, 14, 0, 0, tzinfo=datetime.timezone.utc)
    records = [
        TelemetryRecord(
            session_id=session.id,
            driver_id=driver.id,
            timestamp=base_ts + datetime.timedelta(milliseconds=i * 100),
            speed=200 + (i % 120),
            throttle=75,
            brake=0,
            rpm=11000,
            gear=6,
            drs=0,
            source="test",
        ) for i in range(1000)
    ]
    db_session.bulk_save_objects(records)
    db_session.commit()

    # Benchmark query with limit
    t0 = time.perf_counter()
    query_result = db_session.query(TelemetryRecord).filter(
        TelemetryRecord.session_id == session.id,
        TelemetryRecord.driver_id == driver.id
    ).limit(500).all()
    elapsed = time.perf_counter() - t0

    assert len(query_result) == 500
    assert elapsed < 0.050, f"Telemetry query too slow: {elapsed*1000:.2f}ms"


def test_ml_inference_latency(db_session: Session):
    """Verify that multi-model ML feature extraction and inference executes in < 150ms."""
    season = Season(year=2024, source="test", source_id="2024_ML_PERF")
    circuit = Circuit(name="Bahrain", source="test", source_id="BHR_PERF")
    db_session.add_all([season, circuit])
    db_session.flush()

    race = Race(season_id=season.id, circuit_id=circuit.id, name="Bahrain GP", round_number=1, date=datetime.date(2024, 3, 2), source="test", source_id="R_ML_PERF")
    db_session.add(race)
    db_session.flush()

    session = RaceSession(race_id=race.id, name="Race", source="test", source_id="S_ML_PERF")
    driver = Driver(code="LEC", first_name="Charles", last_name="Leclerc", source="test", source_id="16_PERF")
    db_session.add_all([session, driver])
    db_session.flush()

    # Add 20 laps and stint
    for i in range(1, 21):
        db_session.add(Lap(session_id=session.id, driver_id=driver.id, lap_number=i, lap_duration=92.0 + (i * 0.05), source="test", source_id=f"L_PERF_{i}"))
    db_session.add(Stint(session_id=session.id, driver_id=driver.id, stint_number=1, compound="MEDIUM", lap_start=1, lap_end=20, source="test", source_id="ST_PERF"))
    db_session.commit()

    service = MLService(db_session)

    t0 = time.perf_counter()
    summary = service.generate_session_predictions(session.id)
    elapsed = time.perf_counter() - t0

    assert len(summary.predictions) >= 1
    assert elapsed < 0.150, f"ML inference too slow: {elapsed*1000:.2f}ms"
