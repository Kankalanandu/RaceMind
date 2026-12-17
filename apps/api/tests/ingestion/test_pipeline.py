import pytest

from src.ingestion.pipeline import IngestionPipeline
from src.models.core import Driver
from src.models.ingestion import IngestionStatus


@pytest.mark.asyncio
async def test_demo_provider_pipeline(db_session):
    """
    Verify the mandatory ingestion pipeline:
    Raw -> Validated -> Normalized -> Stored
    Using the Demo adapter to simulate external retrieval.
    """
    pipeline = IngestionPipeline(db_session, "demo")
    job = await pipeline.run_driver_ingestion()
    
    assert job.status == IngestionStatus.SUCCESS
    assert job.records_processed == 20
    
    # Verify records were stored cleanly in the authoritative DB
    drivers = db_session.query(Driver).all()
    assert len(drivers) == 20
    
    # Check deduplication/idempotency by running it again
    job2 = await pipeline.run_driver_ingestion()
    assert job2.status == IngestionStatus.SUCCESS
    
    drivers_after = db_session.query(Driver).all()
    assert len(drivers_after) == 20 # Should not duplicate records
