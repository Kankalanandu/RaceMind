import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.live.service import live_race_service
from src.models.core import Circuit, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.telemetry import TelemetryRecord


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_telemetry_comparison_fallback_and_provenance(db_session):
    circuit = Circuit(name="Test Circuit", length_meters=5000, source="test")
    db_session.add(circuit)
    db_session.commit()

    season = Season(year=2024, source="test")
    db_session.add(season)
    db_session.commit()

    race = Race(
        season_id=season.id,
        name="Test Race",
        circuit_id=circuit.id,
        round_number=1,
        date=datetime.date(2024, 3, 2),
        source="test",
    )
    db_session.add(race)
    db_session.commit()

    rsession = RaceSession(race_id=race.id, name="Race", source="test")
    db_session.add(rsession)
    db_session.commit()

    d1 = Driver(code="HAM", first_name="Lewis", last_name="Hamilton", source="test")
    d2 = Driver(code="VER", first_name="Max", last_name="Verstappen", source="test")
    db_session.add_all([d1, d2])
    db_session.commit()

    # 1. Missing data => UNAVAILABLE
    res = live_race_service.get_telemetry_comparison(db_session, rsession.id, "HAM", "VER", lap=1)
    assert res.status == "UNAVAILABLE"
    assert res.provenance == "UNKNOWN"

    # 2. Add sufficient DEMO data
    base_ts = datetime.datetime(2024, 3, 2, 15, 0, 0, tzinfo=datetime.timezone.utc)
    for i in range(25):
        ts = base_ts + datetime.timedelta(seconds=i)
        t1 = TelemetryRecord(session_id=rsession.id, driver_id=d1.id, timestamp=ts, source="DEMO", speed=200, throttle=50, brake=0)
        t2 = TelemetryRecord(session_id=rsession.id, driver_id=d2.id, timestamp=ts, source="REAL", speed=205, throttle=55, brake=0)
        db_session.add_all([t1, t2])
    db_session.commit()

    res = live_race_service.get_telemetry_comparison(db_session, rsession.id, "HAM", "VER", lap=1)
    assert res.status == "AVAILABLE"
    assert res.provenance == "DEMO"  # Because at least one is DEMO
    assert len(res.samples) > 0

    # 3. Test REAL data
    db_session.query(TelemetryRecord).delete()
    db_session.commit()

    for i in range(25):
        ts = base_ts + datetime.timedelta(seconds=i)
        t1 = TelemetryRecord(session_id=rsession.id, driver_id=d1.id, timestamp=ts, source="REAL", speed=200, throttle=50, brake=0)
        t2 = TelemetryRecord(session_id=rsession.id, driver_id=d2.id, timestamp=ts, source="REAL", speed=205, throttle=55, brake=0)
        db_session.add_all([t1, t2])
    db_session.commit()

    res = live_race_service.get_telemetry_comparison(db_session, rsession.id, "HAM", "VER", lap=1)
    assert res.status == "AVAILABLE"
    assert res.provenance == "REAL"


def test_circuit_length_f003(db_session):
    circuit = Circuit(name="Test Circuit", length_meters=None, source="test")
    db_session.add(circuit)
    season = Season(year=2024, source="test")
    db_session.add(season)
    db_session.commit()
    race = Race(
        season_id=season.id,
        name="Test Race",
        circuit_id=circuit.id,
        round_number=1,
        date=datetime.date(2024, 3, 2),
        source="test",
    )
    db_session.add(race)
    db_session.commit()
    rsession = RaceSession(race_id=race.id, name="Race", source="test")
    db_session.add(rsession)
    db_session.commit()
    d1 = Driver(code="HAM", first_name="Lewis", last_name="Hamilton", source="test")
    d2 = Driver(code="VER", first_name="Max", last_name="Verstappen", source="test")
    db_session.add_all([d1, d2])
    db_session.commit()

    base_ts = datetime.datetime(2024, 3, 2, 15, 0, 0, tzinfo=datetime.timezone.utc)
    for i in range(25):
        ts = base_ts + datetime.timedelta(seconds=i)
        t1 = TelemetryRecord(session_id=rsession.id, driver_id=d1.id, timestamp=ts, source="REAL", speed=200, throttle=50, brake=0)
        t2 = TelemetryRecord(session_id=rsession.id, driver_id=d2.id, timestamp=ts, source="REAL", speed=205, throttle=55, brake=0)
        db_session.add_all([t1, t2])
    db_session.commit()

    res = live_race_service.get_telemetry_comparison(db_session, rsession.id, "HAM", "VER", lap=1)
    assert res.status == "UNAVAILABLE", "Should be unavailable if no circuit length is provided"
