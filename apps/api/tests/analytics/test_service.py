import datetime

from sqlalchemy.orm import Session

from src.analytics.schemas import DataStatus
from src.analytics.service import AnalyticsService
from src.models.core import Circuit, Constructor, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.result import RaceResult


def setup_analytics_data(db_session: Session):
    season = Season(year=2024, source="test", source_id="2024")
    season_empty = Season(year=2025, source="test", source_id="2025")
    db_session.add_all([season, season_empty])
    
    driver1 = Driver(code="VER", first_name="Max", last_name="Verstappen", source="test", source_id="VER")
    driver2 = Driver(code="HAM", first_name="Lewis", last_name="Hamilton", source="test", source_id="HAM")
    driver3 = Driver(code="BOT", first_name="Valtteri", last_name="Bottas", source="test", source_id="BOT")
    driver_nodata = Driver(code="NON", first_name="No", last_name="Data", source="test", source_id="NON")
    db_session.add_all([driver1, driver2, driver3, driver_nodata])
    
    constructor = Constructor(name="Red Bull", source="test", source_id="RB")
    constructor2 = Constructor(name="Mercedes", source="test", source_id="MER")
    db_session.add_all([constructor, constructor2])
    
    circuit = Circuit(name="Test Circuit", source="test", source_id="TC")
    db_session.add(circuit)
    db_session.flush()

    dt = datetime.date(2024, 1, 1)
    race1 = Race(season_id=season.id, circuit_id=circuit.id, name="Race 1", round_number=1, date=dt, source="test", source_id="R1")
    race2 = Race(season_id=season.id, circuit_id=circuit.id, name="Race 2", round_number=2, date=dt, source="test", source_id="R2")
    db_session.add_all([race1, race2])
    db_session.flush()

    session1 = RaceSession(race_id=race1.id, name="Race", source="test", source_id="S1")
    session2 = RaceSession(race_id=race2.id, name="Race", source="test", source_id="S2")
    db_session.add_all([session1, session2])
    db_session.flush()

    # VER wins R1 (25 pts), DNF in R2 (0 pts)
    r1 = RaceResult(session_id=session1.id, driver_id=driver1.id, constructor_id=constructor.id, position=1, points=25, status="Finished", source="test", source_id="RR1")
    r2 = RaceResult(session_id=session2.id, driver_id=driver1.id, constructor_id=constructor.id, position=None, points=0, status="Engine", source="test", source_id="RR2")
    
    # HAM 2nd in R1 (18 pts), 3rd in R2 (15 pts) -> avg finish 2.5, 33 points
    r3 = RaceResult(session_id=session1.id, driver_id=driver2.id, constructor_id=constructor2.id, position=2, points=18, status="Finished", source="test", source_id="RR3")
    r4 = RaceResult(session_id=session2.id, driver_id=driver2.id, constructor_id=constructor2.id, position=3, points=15, status="Finished", source="test", source_id="RR4")

    # BOT DSQ in R1, DNS in R2
    r5 = RaceResult(session_id=session1.id, driver_id=driver3.id, constructor_id=constructor2.id, position=None, points=0, status="DSQ", source="test", source_id="RR5")
    r6 = RaceResult(session_id=session2.id, driver_id=driver3.id, constructor_id=constructor2.id, position=None, points=0, status="DNS", source="test", source_id="RR6")

    db_session.add_all([r1, r2, r3, r4, r5, r6])
    db_session.commit()
    return season, season_empty, driver1, driver2, driver3, driver_nodata, constructor, constructor2

def test_driver_season_analytics(db_session):
    season, season_empty, ver, ham, bot, no_data, _, _ = setup_analytics_data(db_session)
    service = AnalyticsService(db_session)

    # Test VER (1 win, 1 DNF)
    ver_stats = service.calculate_driver_season_performance(season.id, ver.id)
    assert ver_stats.total_points.value == 25.0
    assert ver_stats.average_finish.value == 1.0
    assert ver_stats.dnf_count.value == 1
    assert ver_stats.average_finish.data_status == DataStatus.AVAILABLE

    # Test HAM (2 finishes)
    ham_stats = service.calculate_driver_season_performance(season.id, ham.id)
    assert ham_stats.total_points.value == 33.0
    assert ham_stats.average_finish.value == 2.5
    assert ham_stats.dnf_count.value == 0

    # Test BOT (0 valid finishes, DSQ, DNS)
    bot_stats = service.calculate_driver_season_performance(season.id, bot.id)
    assert bot_stats.total_points.value == 0.0
    assert bot_stats.average_finish.value is None
    assert bot_stats.average_finish.data_status == DataStatus.INSUFFICIENT_DATA
    assert bot_stats.dnf_count.value == 2

    # Test Driver with no races in the given season
    empty_stats = service.calculate_driver_season_performance(season_empty.id, ver.id)
    assert empty_stats.total_points.data_status == DataStatus.UNAVAILABLE
    assert empty_stats.average_finish.data_status == DataStatus.UNAVAILABLE

    # Test Non-existent driver
    no_stats = service.calculate_driver_season_performance(season.id, no_data.id)
    assert no_stats.total_points.data_status == DataStatus.UNAVAILABLE
    assert no_stats.average_finish.data_status == DataStatus.UNAVAILABLE

def test_constructor_season_analytics(db_session):
    season, _, _, _, _, _, constructor, constructor2 = setup_analytics_data(db_session)
    service = AnalyticsService(db_session)

    # Red Bull (VER only)
    stats1 = service.calculate_constructor_season_performance(season.id, constructor.id)
    assert stats1.total_points.value == 25.0
    assert stats1.average_finish.value == 1.0

    # Mercedes (HAM + BOT)
    stats2 = service.calculate_constructor_season_performance(season.id, constructor2.id)
    assert stats2.total_points.value == 33.0 # HAM 33, BOT 0
    assert stats2.average_finish.value == 2.5 # HAM 2.5, BOT None -> overall 2.5
