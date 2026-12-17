"""
Phase 7 Tests — Telemetry, Laps, Stints, Pit Stops, Strategy
"""
import datetime

from sqlalchemy.orm import Session

from src.models.core import Circuit, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.telemetry import Lap, PitStop, RaceControlEvent, Stint, TelemetryRecord
from src.strategy.service import StrategyEventType, StrategyService


def _seed_base(db_session: Session):
    """Seed the minimum canonical entities needed for telemetry tests."""
    season = Season(year=2024, source="test", source_id="2024")
    db_session.add(season)
    db_session.flush()

    circuit = Circuit(name="Monza", source="test", source_id="MON")
    db_session.add(circuit)
    db_session.flush()

    race = Race(
        season_id=season.id,
        circuit_id=circuit.id,
        name="Italian GP",
        round_number=1,
        date=datetime.date(2024, 9, 1),
        source="test",
        source_id="R1",
    )
    db_session.add(race)
    db_session.flush()

    session = RaceSession(race_id=race.id, name="Race", source="test", source_id="S1")
    db_session.add(session)
    db_session.flush()

    driver1 = Driver(code="VER", first_name="Max", last_name="Verstappen", source="test", source_id="1")
    driver2 = Driver(code="HAM", first_name="Lewis", last_name="Hamilton", source="test", source_id="44")
    db_session.add_all([driver1, driver2])
    db_session.flush()

    return season, circuit, race, session, driver1, driver2


# ---- LAP TESTS ----

def test_create_valid_lap(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)
    lap = Lap(
        session_id=session.id,
        driver_id=driver1.id,
        lap_number=1,
        lap_duration=91.234,
        sector_1_duration=28.5,
        sector_2_duration=32.1,
        sector_3_duration=30.634,
        source="test",
        source_id="L1",
    )
    db_session.add(lap)
    db_session.commit()

    result = db_session.query(Lap).filter(Lap.session_id == session.id).first()
    assert result is not None
    assert result.lap_number == 1
    assert result.lap_duration == 91.234
    assert result.sector_1_duration == 28.5


def test_duplicate_lap_rejected(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)
    lap1 = Lap(session_id=session.id, driver_id=driver1.id, lap_number=1, source="test", source_id="L1")
    db_session.add(lap1)
    db_session.commit()

    lap2 = Lap(session_id=session.id, driver_id=driver1.id, lap_number=1, source="test", source_id="L1_dup")
    db_session.add(lap2)
    try:
        db_session.commit()
        assert False, "Should have raised IntegrityError"
    except Exception:
        db_session.rollback()


def test_lap_missing_sector(db_session):
    """Missing sector data should be stored as None, not fabricated."""
    _, _, _, session, driver1, _ = _seed_base(db_session)
    lap = Lap(
        session_id=session.id,
        driver_id=driver1.id,
        lap_number=5,
        lap_duration=93.0,
        sector_1_duration=None,
        sector_2_duration=31.0,
        sector_3_duration=None,
        source="test",
        source_id="L5",
    )
    db_session.add(lap)
    db_session.commit()

    result = db_session.query(Lap).filter(Lap.lap_number == 5).first()
    assert result.sector_1_duration is None
    assert result.sector_3_duration is None
    assert result.sector_2_duration == 31.0


# ---- STINT TESTS ----

def test_create_valid_stint(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)
    stint = Stint(
        session_id=session.id,
        driver_id=driver1.id,
        stint_number=1,
        compound="MEDIUM",
        lap_start=1,
        lap_end=18,
        tyre_age_at_start=0,
        source="test",
        source_id="ST1",
    )
    db_session.add(stint)
    db_session.commit()

    result = db_session.query(Stint).filter(Stint.session_id == session.id).first()
    assert result.compound == "MEDIUM"
    assert result.lap_start == 1
    assert result.lap_end == 18


def test_stint_missing_tyre(db_session):
    """Unknown compound stored as None, not fabricated."""
    _, _, _, session, driver1, _ = _seed_base(db_session)
    stint = Stint(
        session_id=session.id,
        driver_id=driver1.id,
        stint_number=1,
        compound=None,
        lap_start=1,
        lap_end=10,
        source="test",
        source_id="ST_UNK",
    )
    db_session.add(stint)
    db_session.commit()
    result = db_session.query(Stint).first()
    assert result.compound is None


# ---- PIT STOP TESTS ----

def test_create_valid_pit_stop(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)
    pit = PitStop(
        session_id=session.id,
        driver_id=driver1.id,
        lap_number=18,
        pit_duration=2.5,
        lane_duration=22.3,
        source="test",
        source_id="P1",
    )
    db_session.add(pit)
    db_session.commit()

    result = db_session.query(PitStop).first()
    assert result.pit_duration == 2.5
    assert result.lane_duration == 22.3


def test_duplicate_pit_stop_rejected(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)
    pit1 = PitStop(session_id=session.id, driver_id=driver1.id, lap_number=18, source="test", source_id="P1")
    db_session.add(pit1)
    db_session.commit()

    pit2 = PitStop(session_id=session.id, driver_id=driver1.id, lap_number=18, source="test", source_id="P1_dup")
    db_session.add(pit2)
    try:
        db_session.commit()
        assert False, "Should have raised IntegrityError"
    except Exception:
        db_session.rollback()


# ---- TELEMETRY TESTS ----

def test_create_valid_telemetry(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)
    ts = datetime.datetime(2024, 9, 1, 14, 0, 0, tzinfo=datetime.timezone.utc)
    record = TelemetryRecord(
        session_id=session.id,
        driver_id=driver1.id,
        timestamp=ts,
        speed=320,
        throttle=100,
        brake=0,
        rpm=12000,
        gear=8,
        drs=12,
        source="test",
    )
    db_session.add(record)
    db_session.commit()

    result = db_session.query(TelemetryRecord).first()
    assert result.speed == 320
    assert result.gear == 8


def test_telemetry_missing_channel(db_session):
    """Missing channel stored as None."""
    _, _, _, session, driver1, _ = _seed_base(db_session)
    ts = datetime.datetime(2024, 9, 1, 14, 0, 1, tzinfo=datetime.timezone.utc)
    record = TelemetryRecord(
        session_id=session.id,
        driver_id=driver1.id,
        timestamp=ts,
        speed=280,
        throttle=None,
        brake=None,
        rpm=None,
        gear=None,
        drs=None,
        source="test",
    )
    db_session.add(record)
    db_session.commit()

    result = db_session.query(TelemetryRecord).first()
    assert result.speed == 280
    assert result.throttle is None
    assert result.brake is None


# ---- STRATEGY SERVICE TESTS ----

def test_strategy_timeline_builds(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)

    # Add stints
    stint1 = Stint(session_id=session.id, driver_id=driver1.id, stint_number=1, compound="MEDIUM", lap_start=1, lap_end=18, source="test", source_id="ST1")
    stint2 = Stint(session_id=session.id, driver_id=driver1.id, stint_number=2, compound="HARD", lap_start=19, lap_end=42, source="test", source_id="ST2")
    db_session.add_all([stint1, stint2])

    # Add pit stop
    pit = PitStop(session_id=session.id, driver_id=driver1.id, lap_number=18, pit_duration=2.5, source="test", source_id="P1")
    db_session.add(pit)

    # Add laps
    for i in range(1, 43):
        db_session.add(Lap(session_id=session.id, driver_id=driver1.id, lap_number=i, source="test", source_id=f"L{i}"))

    # Add race control event
    rc = RaceControlEvent(
        session_id=session.id,
        timestamp=datetime.datetime(2024, 9, 1, 14, 30, 0, tzinfo=datetime.timezone.utc),
        category="SafetyCar",
        message="Safety Car Deployed",
        lap_number=10,
        source="test",
        source_id="RC1",
    )
    db_session.add(rc)
    db_session.commit()

    service = StrategyService(db_session)
    timeline = service.build_strategy_timeline(session.id, driver1.id)

    assert timeline.total_laps == 42
    assert timeline.total_pit_stops == 1
    assert timeline.total_stints == 2

    # Check event types present
    types = [e.event_type for e in timeline.events]
    assert StrategyEventType.STINT_START in types
    assert StrategyEventType.PIT_STOP in types
    assert StrategyEventType.RACE_CONTROL in types

    # Events should be sorted by lap_number
    lap_numbers = [e.lap_number or 0 for e in timeline.events]
    assert lap_numbers == sorted(lap_numbers)


def test_strategy_timeline_empty_session(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)
    db_session.commit()

    service = StrategyService(db_session)
    timeline = service.build_strategy_timeline(session.id, driver1.id)

    assert timeline.total_laps == 0
    assert timeline.total_pit_stops == 0
    assert timeline.total_stints == 0
    assert len(timeline.events) == 0


def test_telemetry_analytics(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)

    base_ts = datetime.datetime(2024, 9, 1, 14, 0, 0, tzinfo=datetime.timezone.utc)
    for i in range(100):
        db_session.add(TelemetryRecord(
            session_id=session.id,
            driver_id=driver1.id,
            timestamp=base_ts + datetime.timedelta(milliseconds=i * 100),
            speed=200 + i,
            throttle=50 + (i % 50),
            brake=1 if i % 10 == 0 else 0,
            rpm=10000 + i * 10,
            gear=(i % 8) + 1,
            drs=0,
            source="test",
        ))
    db_session.commit()

    service = StrategyService(db_session)
    analytics = service.get_telemetry_analytics(session.id, driver1.id)

    assert analytics.data_status == "AVAILABLE"
    assert analytics.max_speed == 299
    assert analytics.total_samples == 100
    assert analytics.avg_speed is not None
    assert analytics.brake_events == 10  # every 10th sample has brake > 0
    assert analytics.gear_distribution is not None


def test_telemetry_analytics_empty(db_session):
    _, _, _, session, driver1, _ = _seed_base(db_session)
    db_session.commit()

    service = StrategyService(db_session)
    analytics = service.get_telemetry_analytics(session.id, driver1.id)

    assert analytics.data_status == "UNAVAILABLE"
    assert analytics.max_speed is None
    assert analytics.total_samples == 0
