import pytest

from src.ingestion.pipeline import IngestionPipeline
from src.models.core import Circuit, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.ingestion import IngestionStatus


@pytest.mark.asyncio
async def test_meeting_session_ingestion(db_session):
    pipeline = IngestionPipeline(db_session, "demo")
    
    # 1. Ingest Meetings (Seasons, Circuits, Races)
    job = await pipeline.run_meeting_ingestion()
    assert job.status == IngestionStatus.SUCCESS
    
    seasons = db_session.query(Season).all()
    assert len(seasons) == 1
    assert seasons[0].year == 2024
    
    circuits = db_session.query(Circuit).all()
    assert len(circuits) == 2
    
    races = db_session.query(Race).all()
    assert len(races) == 2
    
    # 2. Ingest Sessions
    session_job = await pipeline.run_session_ingestion()
    assert session_job.status == IngestionStatus.SUCCESS
    
    sessions = db_session.query(RaceSession).all()
    assert len(sessions) == 3 # 3 sessions in sample data
    
    # 3. Test Deduplication
    job_dup = await pipeline.run_meeting_ingestion()
    assert job_dup.status == IngestionStatus.SUCCESS
    assert len(db_session.query(Race).all()) == 2
    
    session_job_dup = await pipeline.run_session_ingestion()
    assert session_job_dup.status == IngestionStatus.SUCCESS
    assert len(db_session.query(RaceSession).all()) == 3
    
    # 4. Ingest Results
    # First we need to ingest drivers because results reference them
    driver_job = await pipeline.run_driver_ingestion()
    assert driver_job.status == IngestionStatus.SUCCESS
    
    result_job = await pipeline.run_result_ingestion()
    assert result_job.status == IngestionStatus.SUCCESS
    
    from src.models.result import RaceResult
    results = db_session.query(RaceResult).all()
    assert len(results) == 20

