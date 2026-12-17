from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.ml.features import FeatureExtractor
from src.models.core import Circuit, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.result import RaceResult


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_feature_extractor_avoids_leakage(db_session):
    # Setup seasons, circuits, races, and sessions
    season = Season(year=2024, source="test")
    circuit = Circuit(name="Test Circuit", length_meters=5412, source="test")
    driver = Driver(code="VER", first_name="Max", last_name="Verstappen", source="test")
    db_session.add_all([season, circuit, driver])
    db_session.commit()

    race1 = Race(season_id=season.id, circuit_id=circuit.id, name="Race 1", round_number=1, date=datetime(2024, 3, 1).date(), source="test")
    race2 = Race(season_id=season.id, circuit_id=circuit.id, name="Race 2", round_number=2, date=datetime(2024, 3, 8).date(), source="test")
    db_session.add_all([race1, race2])
    db_session.commit()

    session1 = RaceSession(race_id=race1.id, name="Race", start_time=datetime(2024, 3, 1, 15, 0), source="test")
    session2 = RaceSession(race_id=race2.id, name="Race", start_time=datetime(2024, 3, 8, 15, 0), source="test")
    db_session.add_all([session1, session2])
    db_session.commit()

    # Result for race 1 (past) - 1st place, 25 pts
    res1 = RaceResult(session_id=session1.id, driver_id=driver.id, position=1, points=25, source="test")
    # Result for race 2 (current) - should be excluded from extraction for session2 - 5th place, 10 pts
    res2 = RaceResult(session_id=session2.id, driver_id=driver.id, position=5, points=10, source="test")
    # Also add a future race result for round 3
    race3 = Race(season_id=season.id, circuit_id=circuit.id, name="Race 3", round_number=3, date=datetime(2024, 3, 15).date(), source="test")
    db_session.add(race3)
    db_session.commit()
    session3 = RaceSession(race_id=race3.id, name="Race", start_time=datetime(2024, 3, 15, 15, 0), source="test")
    db_session.add(session3)
    db_session.commit()
    res3 = RaceResult(session_id=session3.id, driver_id=driver.id, position=2, points=18, source="test")
    db_session.add_all([res1, res2, res3])
    db_session.commit()

    extractor = FeatureExtractor(db_session)
    features = extractor.extract_driver_features(session_id=session2.id, driver_id=driver.id)

    # Assertions
    assert features["season_avg_finish"] == 1.0, "Should only include past races"
    assert features["season_total_points"] == 25.0, "Should only include past races"
