import pytest
from fastapi.testclient import TestClient

from src.ingestion.pipeline import IngestionPipeline
from src.ingestion.validation import DataQualityValidator
from src.models.core import Driver
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.integration import DataSource
from src.models.mixins import DataQualityStatus
from src.models.result import RaceResult
from src.models.telemetry import Lap, PitStop, RaceControlEvent, Stint, WeatherObservation


@pytest.mark.asyncio
async def test_full_demo_ingestion_pipeline(db_session):
    """
    Test running the entire end-to-end ingestion pipeline with the demo provider.
    Verifies all entities are populated with valid relationships and provenance.
    """
    pipeline = IngestionPipeline(db=db_session, provider_name="demo")
    results = await pipeline.run_full_ingestion()

    assert results["status"] == "COMPLETED"
    assert results["drivers"] == "SUCCESS"
    assert results["meetings"] == "SUCCESS"
    assert results["sessions"] == "SUCCESS"
    assert results["results"] == "SUCCESS"
    assert results["laps_processed"] > 0
    assert results["stints_processed"] > 0
    assert results["pit_stops_processed"] > 0
    assert results["weather_processed"] > 0
    assert results["race_control_processed"] > 0
    assert results["telemetry_processed"] > 0

    # Verify Data Source registry
    ds = db_session.query(DataSource).filter(DataSource.name == "demo").first()
    assert ds is not None
    assert "sample_data" in ds.provider_url

    # Verify Core entities
    drivers = db_session.query(Driver).all()
    assert len(drivers) == 20
    ver = db_session.query(Driver).filter(Driver.code == "VER").first()
    assert ver is not None
    assert ver.last_name == "Verstappen"

    races = db_session.query(Race).all()
    assert len(races) >= 1
    sessions = db_session.query(RaceSession).all()
    assert len(sessions) >= 1

    # Verify Race Results
    res_list = db_session.query(RaceResult).all()
    assert len(res_list) == 20

    # Verify Telemetry & Strategy Entities
    laps = db_session.query(Lap).all()
    assert len(laps) >= 15
    stints = db_session.query(Stint).all()
    assert len(stints) >= 5
    pits = db_session.query(PitStop).all()
    assert len(pits) >= 3
    rc_events = db_session.query(RaceControlEvent).all()
    assert len(rc_events) >= 3

    # Verify Weather observations and data quality status
    weather_obs = db_session.query(WeatherObservation).all()
    assert len(weather_obs) >= 4
    for obs in weather_obs:
        assert obs.data_quality_status == DataQualityStatus.VERIFIED
        assert obs.air_temperature is not None
        assert obs.track_temperature is not None


@pytest.mark.asyncio
async def test_full_ingestion_idempotency(db_session):
    """
    Test that executing full ingestion twice does not create duplicate rows
    for core or telemetry models.
    """
    pipeline = IngestionPipeline(db=db_session, provider_name="demo")
    await pipeline.run_full_ingestion()

    driver_count_1 = db_session.query(Driver).count()
    result_count_1 = db_session.query(RaceResult).count()
    lap_count_1 = db_session.query(Lap).count()
    stint_count_1 = db_session.query(Stint).count()
    pit_count_1 = db_session.query(PitStop).count()
    weather_count_1 = db_session.query(WeatherObservation).count()

    # Run second time
    await pipeline.run_full_ingestion()

    assert db_session.query(Driver).count() == driver_count_1
    assert db_session.query(RaceResult).count() == result_count_1
    assert db_session.query(Lap).count() == lap_count_1
    assert db_session.query(Stint).count() == stint_count_1
    assert db_session.query(PitStop).count() == pit_count_1
    assert db_session.query(WeatherObservation).count() == weather_count_1


def test_data_quality_validation():
    """
    Verify DataQualityValidator rules across drivers, laps, telemetry, and weather.
    """
    from src.ingestion.validation import DataQualityError

    # 1. Driver validation
    valid_driver = DataQualityValidator.validate_driver({
        "code": "ham",
        "first_name": " Lewis ",
        "last_name": " Hamilton ",
        "source_id": "44",
        "source": "demo"
    })
    assert valid_driver["code"] == "HAM"
    assert valid_driver["first_name"] == "Lewis"
    assert valid_driver["last_name"] == "Hamilton"

    with pytest.raises(DataQualityError):
        DataQualityValidator.validate_driver({
            "code": "",
            "first_name": "",
            "last_name": ""
        })

    # 2. Lap validation
    valid_lap = DataQualityValidator.validate_lap({
        "lap_duration": 91.543,
        "sector_1_duration": 29.1,
        "sector_2_duration": 39.4,
        "sector_3_duration": 23.043,
        "lap_number": 1
    })
    assert valid_lap["lap_duration"] == 91.543

    with pytest.raises(DataQualityError):
        DataQualityValidator.validate_lap({
            "lap_duration": 10.0,  # Too short (< 45s)
            "sector_1_duration": 1.0,
            "lap_number": 2
        })

    # 3. Telemetry validation
    valid_telem = DataQualityValidator.validate_telemetry({
        "speed": 312,
        "throttle": 100,
        "brake": 0,
        "rpm": 11500,
        "gear": 7
    })
    assert valid_telem["speed"] == 312
    assert valid_telem["gear"] == 7

    with pytest.raises(DataQualityError):
        DataQualityValidator.validate_telemetry({
            "speed": 550,  # Excessive speed (> 420)
            "throttle": 150,  # > 100
            "brake": -10,
            "rpm": 25000,
            "gear": 12
        })

    # 4. Weather validation
    valid_weather = DataQualityValidator.validate_weather({
        "air_temperature": 24.5,
        "track_temperature": 32.0,
        "humidity": 45.0,
        "rainfall": False
    })
    assert valid_weather["air_temperature"] == 24.5
    assert valid_weather["humidity"] == 45.0

    with pytest.raises(DataQualityError):
        DataQualityValidator.validate_weather({
            "air_temperature": 120.0,  # Unrealistically hot
            "track_temperature": -50.0,
            "humidity": 150.0  # > 100%
        })


def test_admin_and_events_api_flow(client: TestClient, db_session):
    """
    Test Admin Ingestion endpoints and Events API extensions end-to-end.
    """
    # 0. Register & login admin user
    from src.models.user import User
    user_data = {
        "email": "pipeline_admin@racemind.ai",
        "password": "testpassword123"
    }
    client.post("/api/v1/auth/register", json=user_data)
    user = db_session.query(User).filter(User.email == "pipeline_admin@racemind.ai").first()
    if user:
        user.is_superuser = True
        db_session.commit()
    login_resp = client.post(
        "/api/v1/auth/login",
        data={"username": "pipeline_admin@racemind.ai", "password": "testpassword123"}
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Trigger full ingestion synchronously via admin API
    resp = client.post("/api/v1/admin/ingest/all/demo?sync=true", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "Full ingestion completed" in data["message"]
    assert data["results"]["status"] == "COMPLETED"

    # 2. Check admin ingestion status
    resp_status = client.get("/api/v1/admin/ingest/status", headers=headers)
    assert resp_status.status_code == 200
    jobs = resp_status.json()
    assert len(jobs) > 0

    # 3. Check admin data sources
    resp_sources = client.get("/api/v1/admin/ingest/sources", headers=headers)
    assert resp_sources.status_code == 200
    sources = resp_sources.json()
    assert any(s["name"] == "demo" for s in sources)

    # 4. Check Events summary
    resp_sum = client.get("/api/v1/events/summary")
    assert resp_sum.status_code == 200
    summary = resp_sum.json()
    assert summary["drivers"] == 20
    assert summary["laps"] > 0
    assert summary["stints"] > 0
    assert summary["pit_stops"] > 0
    assert summary["weather_records"] > 0
    assert summary["latest_session"] is not None

    session_id = summary["latest_session"]["id"]

    # 5. Check paginated laps
    resp_laps = client.get(f"/api/v1/events/sessions/{session_id}/laps?limit=5&offset=0")
    assert resp_laps.status_code == 200
    lap_data = resp_laps.json()
    assert "items" in lap_data
    assert len(lap_data["items"]) <= 5
    assert lap_data["total"] > 0

    # 6. Check stints
    resp_stints = client.get(f"/api/v1/events/sessions/{session_id}/stints")
    assert resp_stints.status_code == 200
    stints_data = resp_stints.json()
    assert len(stints_data) > 0

    # 7. Check pit stops
    resp_pits = client.get(f"/api/v1/events/sessions/{session_id}/pit-stops")
    assert resp_pits.status_code == 200
    pits_data = resp_pits.json()
    assert len(pits_data) > 0

    # 8. Check weather
    resp_weather = client.get(f"/api/v1/events/sessions/{session_id}/weather")
    assert resp_weather.status_code == 200
    weather_data = resp_weather.json()
    assert len(weather_data) > 0

