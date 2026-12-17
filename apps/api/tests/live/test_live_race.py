"""
Phase 11 Tests — Live Race Intelligence & Mission Control Engine
"""
import datetime

from sqlalchemy.orm import Session

from src.live.service import live_race_service
from src.models.core import Circuit, Constructor, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.result import RaceResult
from src.models.telemetry import Lap, PitStop, RaceControlEvent, Stint, TelemetryRecord


def _seed_live_race_data(db: Session):
    season = Season(year=2024, source="test", source_id="2024")
    db.add(season)
    db.flush()

    circuit = Circuit(
        name="Bahrain International Circuit",
        length_meters=5412.0,
        source="test",
        source_id="BHR",
    )
    db.add(circuit)
    db.flush()

    race = Race(
        season_id=season.id,
        circuit_id=circuit.id,
        name="Bahrain Grand Prix",
        round_number=1,
        date=datetime.date(2024, 3, 2),
        source="test",
        source_id="R1",
    )
    db.add(race)
    db.flush()

    race_session = RaceSession(race_id=race.id, name="Race", source="test", source_id="S1")
    db.add(race_session)
    db.flush()

    c1 = Constructor(name="Red Bull Racing", source="test", source_id="RBR")
    c2 = Constructor(name="Ferrari", source="test", source_id="FER")
    c3 = Constructor(name="Mercedes", source="test", source_id="MER")
    db.add_all([c1, c2, c3])
    db.flush()

    d1 = Driver(code="VER", first_name="Max", last_name="Verstappen", source="test", source_id="1")
    d2 = Driver(code="LEC", first_name="Charles", last_name="Leclerc", source="test", source_id="16")
    d3 = Driver(code="HAM", first_name="Lewis", last_name="Hamilton", source="test", source_id="44")
    db.add_all([d1, d2, d3])
    db.flush()

    r1 = RaceResult(
        session_id=race_session.id,
        driver_id=d1.id,
        constructor_id=c1.id,
        position=1,
        position_text="1",
        points=25.0,
        laps=57,
        status="Finished",
        source="test",
    )
    r2 = RaceResult(
        session_id=race_session.id,
        driver_id=d2.id,
        constructor_id=c2.id,
        position=2,
        position_text="2",
        points=18.0,
        laps=57,
        status="Finished",
        source="test",
    )
    r3 = RaceResult(
        session_id=race_session.id,
        driver_id=d3.id,
        constructor_id=c3.id,
        position=3,
        position_text="3",
        points=15.0,
        laps=56,
        status="Finished",
        source="test",
    )
    db.add_all([r1, r2, r3])
    db.flush()

    # Seed 10 laps for d1, 10 laps for d2, 9 laps for d3
    for lap_idx in range(1, 11):
        # Driver 1: lap duration 90.0s, Sector 1: 28.0 (session best)
        db.add(
            Lap(
                session_id=race_session.id,
                driver_id=d1.id,
                lap_number=lap_idx,
                lap_duration=90.0,
                sector_1_duration=28.0,
                sector_2_duration=32.0,
                sector_3_duration=30.0,
                source="test",
            )
        )
        # Driver 2: lap duration 90.2s, Sector 1: 28.2 (personal best)
        db.add(
            Lap(
                session_id=race_session.id,
                driver_id=d2.id,
                lap_number=lap_idx,
                lap_duration=90.2,
                sector_1_duration=28.2,
                sector_2_duration=32.1,
                sector_3_duration=29.9,  # S3 overall best for d2
                source="test",
            )
        )
        if lap_idx < 10:
            db.add(
                Lap(
                    session_id=race_session.id,
                    driver_id=d3.id,
                    lap_number=lap_idx,
                    lap_duration=91.5,
                    sector_1_duration=28.8,
                    sector_2_duration=32.5,
                    sector_3_duration=30.2,
                    source="test",
                )
            )

    # Stints
    db.add(
        Stint(
            session_id=race_session.id,
            driver_id=d1.id,
            stint_number=1,
            compound="SOFT",
            lap_start=1,
            lap_end=15,
            tyre_age_at_start=0,
            source="test",
        )
    )
    db.add(
        Stint(
            session_id=race_session.id,
            driver_id=d2.id,
            stint_number=1,
            compound="MEDIUM",
            lap_start=1,
            lap_end=22,
            tyre_age_at_start=0,
            source="test",
        )
    )

    # Pit stop
    db.add(
        PitStop(
            session_id=race_session.id,
            driver_id=d3.id,
            lap_number=8,
            pit_duration=2.4,
            lane_duration=21.2,
            source="test",
        )
    )

    # Race control event
    db.add(
        RaceControlEvent(
            session_id=race_session.id,
            timestamp=datetime.datetime(2024, 3, 2, 15, 10, 0, tzinfo=datetime.timezone.utc),
            category="Flag",
            message="YELLOW IN SECTOR 2",
            lap_number=5,
            source="test",
        )
    )

    # Telemetry samples for VER and LEC
    base_ts = datetime.datetime(2024, 3, 2, 15, 0, 0, tzinfo=datetime.timezone.utc)
    for idx in range(50):
        ts = base_ts + datetime.timedelta(seconds=idx)
        db.add(
            TelemetryRecord(
                session_id=race_session.id,
                driver_id=d1.id,
                timestamp=ts,
                speed=220 + (idx % 40),
                throttle=80,
                brake=0,
                source="REAL",
            )
        )
        db.add(
            TelemetryRecord(
                session_id=race_session.id,
                driver_id=d2.id,
                timestamp=ts,
                speed=215 + (idx % 40),
                throttle=78,
                brake=0,
                source="REAL",
            )
        )

    db.commit()
    return race_session, d1, d2, d3


def test_live_session_state(db_session):
    race_session, _, _, _ = _seed_live_race_data(db_session)

    state = live_race_service.get_session_state(db_session, race_session.id, lap=10)
    assert state.session_id == race_session.id
    assert state.circuit_name == "Bahrain International Circuit"
    assert state.current_lap == 10
    assert state.total_laps == 57
    assert state.track_status in ["GREEN", "YELLOW"]
    assert state.total_drivers == 3


def test_timing_tower_order_and_intervals(db_session):
    race_session, d1, d2, d3 = _seed_live_race_data(db_session)

    tower = live_race_service.get_timing_tower(db_session, race_session.id, lap=10)
    assert len(tower) == 3

    # Position 1: VER (10 laps, 900.0s)
    p1 = tower[0]
    assert p1.driver_code == "VER"
    assert p1.position == 1
    assert p1.gap_to_leader == 0.0
    assert p1.interval_to_ahead == 0.0
    assert p1.current_compound == "SOFT"
    assert p1.tyre_age == 10

    # Position 2: LEC (10 laps, 902.0s -> gap 2.0s)
    p2 = tower[1]
    assert p2.driver_code == "LEC"
    assert p2.position == 2
    assert p2.gap_to_leader == 2.0
    assert p2.interval_to_ahead == 2.0
    assert p2.current_compound == "MEDIUM"

    # Position 3: HAM (9 laps -> behind)
    p3 = tower[2]
    assert p3.driver_code == "HAM"
    assert p3.position == 3
    assert p3.pit_stops == 1


def test_sector_status_classification(db_session):
    race_session, d1, d2, _ = _seed_live_race_data(db_session)

    tower = live_race_service.get_timing_tower(db_session, race_session.id, lap=10)
    p1 = next(t for t in tower if t.driver_code == "VER")
    p2 = next(t for t in tower if t.driver_code == "LEC")

    # VER had fastest Sector 1 (28.0)
    assert p1.s1_status == "PURPLE"

    # LEC had fastest Sector 3 (29.9)
    assert p2.s3_status == "PURPLE"


def test_live_pit_window_and_undercut_alert(db_session):
    race_session, _, _, _ = _seed_live_race_data(db_session)

    alerts = live_race_service.get_pit_alerts(db_session, race_session.id, lap=10)
    assert len(alerts) >= 2

    ver_alert = next(a for a in alerts if a.driver_code == "VER")
    # LEC is 2.0s behind VER -> triggers undercut threat
    assert len(ver_alert.undercut_threats) > 0
    threat = ver_alert.undercut_threats[0]
    assert threat.driver_code == "LEC"
    assert threat.threat_level in ["MODERATE", "CRITICAL"]


def test_live_telemetry_comparison(db_session):
    race_session, _, _, _ = _seed_live_race_data(db_session)

    comparison = live_race_service.get_telemetry_comparison(
        db_session, race_session.id, "VER", "LEC", lap=10
    )
    assert comparison.driver_1 == "VER"
    assert comparison.driver_2 == "LEC"
    assert len(comparison.samples) == 50

    s0 = comparison.samples[0]
    assert s0.driver_1_speed is not None
    assert s0.driver_2_speed is not None
    assert s0.speed_delta == (s0.driver_1_speed - s0.driver_2_speed)


def test_replay_clock_mechanics(db_session):
    race_session, _, _, _ = _seed_live_race_data(db_session)

    # Initial tick
    live_race_service.set_replay_lap(race_session.id, 5, max_laps=57)
    assert live_race_service.get_replay_lap(race_session.id) == 5

    # Advance tick
    adv = live_race_service.advance_replay_lap(race_session.id, step=3, max_laps=57)
    assert adv == 8

    # Reset
    res = live_race_service.reset_replay_lap(race_session.id)
    assert res == 1


def test_live_api_endpoints(client, db_session):
    race_session, _, _, _ = _seed_live_race_data(db_session)

    # 1. State endpoint
    r_state = client.get(f"/api/v1/live/sessions/{race_session.id}/state")
    assert r_state.status_code == 200
    assert "current_lap" in r_state.json()

    # 2. Timing Tower endpoint
    r_tower = client.get(f"/api/v1/live/sessions/{race_session.id}/timing-tower")
    assert r_tower.status_code == 200
    assert len(r_tower.json()) == 3

    # 3. Race Control endpoint
    r_rc = client.get(f"/api/v1/live/sessions/{race_session.id}/race-control")
    assert r_rc.status_code == 200
    assert isinstance(r_rc.json(), list)

    # 4. Pit Alerts endpoint
    r_pit = client.get(f"/api/v1/live/sessions/{race_session.id}/pit-alerts")
    assert r_pit.status_code == 200
    assert len(r_pit.json()) >= 1

    # 5. Telemetry Comparison endpoint
    r_telem = client.get(
        f"/api/v1/live/sessions/{race_session.id}/telemetry-comparison?driver_1=VER&driver_2=LEC"
    )
    assert r_telem.status_code == 200
    assert len(r_telem.json()["samples"]) == 50

    # 6. Tick endpoint
    r_tick = client.post(f"/api/v1/live/sessions/{race_session.id}/tick?step=1")
    assert r_tick.status_code == 200

    # 7. Reset endpoint
    r_reset = client.post(f"/api/v1/live/sessions/{race_session.id}/reset")
    assert r_reset.status_code == 200
    assert r_reset.json()["current_lap"] == 1
