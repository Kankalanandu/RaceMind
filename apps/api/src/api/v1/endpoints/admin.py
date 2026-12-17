from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.deps import get_current_superuser, get_db
from src.ingestion.pipeline import IngestionPipeline
from src.models.core import Circuit, Constructor, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.ingestion import IngestionJob
from src.models.integration import DataSource
from src.models.result import RaceResult
from src.models.telemetry import Lap, PitStop, Stint, TelemetryRecord, WeatherObservation
from src.models.user import User

router = APIRouter(prefix="/admin", tags=["Admin"])


async def _run_driver_pipeline(db: Session, provider: str):
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    await pipeline.run_driver_ingestion()


# --- System Overview & Health ---

@router.get("/overview")
def get_admin_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Returns high-level administrative health, database status, ingestion job summary,
    registered data sources, and full database coverage ledger.
    """
    jobs = db.query(IngestionJob).all()
    total_jobs = len(jobs)
    successful_jobs = sum(1 for j in jobs if (j.status.value if hasattr(j.status, "value") else str(j.status)) == "SUCCESS")
    failed_jobs = sum(1 for j in jobs if (j.status.value if hasattr(j.status, "value") else str(j.status)) == "FAILED")
    running_jobs = sum(1 for j in jobs if (j.status.value if hasattr(j.status, "value") else str(j.status)) == "RUNNING")

    last_sync = None
    completed = [j.completed_at for j in jobs if j.completed_at]
    if completed:
        last_sync = max(completed).isoformat()

    sources = db.query(DataSource).all()

    return {
        "system_health": "HEALTHY",
        "database_status": "CONNECTED",
        "database_dialect": db.bind.dialect.name if db.bind else "sqlite",
        "jobs_summary": {
            "total_jobs": total_jobs,
            "successful_jobs": successful_jobs,
            "failed_jobs": failed_jobs,
            "running_jobs": running_jobs,
            "last_sync_timestamp": last_sync,
        },
        "data_sources": [
            {
                "id": s.id,
                "name": s.name,
                "provider_url": s.provider_url,
                "description": s.description,
                "status": "ACTIVE",
            }
            for s in sources
        ],
        "coverage_ledger": {
            "drivers": db.query(Driver).count(),
            "constructors": db.query(Constructor).count(),
            "seasons": db.query(Season).count(),
            "circuits": db.query(Circuit).count(),
            "races": db.query(Race).count(),
            "sessions": db.query(RaceSession).count(),
            "results": db.query(RaceResult).count(),
            "laps": db.query(Lap).count(),
            "stints": db.query(Stint).count(),
            "pit_stops": db.query(PitStop).count(),
            "weather_observations": db.query(WeatherObservation).count(),
            "telemetry_records": db.query(TelemetryRecord).count(),
        },
    }


# --- Ingestion Status & Audit Ledger ---

@router.get("/status")
@router.get("/ingest/status")
def get_ingestion_status(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Returns recent ingestion jobs and execution history.
    """
    jobs = db.query(IngestionJob).order_by(IngestionJob.id.desc()).limit(limit).all()
    return [
        {
            "id": job.id,
            "provider": job.provider,
            "entity_type": job.entity_type,
            "status": job.status.value if hasattr(job.status, "value") else str(job.status),
            "records_processed": job.records_processed,
            "error_message": job.error_message,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "created_at": job.created_at.isoformat() if job.created_at else None,
        }
        for job in jobs
    ]


@router.get("/sources")
@router.get("/ingest/sources")
def get_data_sources(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Returns registered data sources and their provenance metadata.
    """
    sources = db.query(DataSource).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "provider_url": s.provider_url,
            "description": s.description,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }
        for s in sources
    ]


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Returns traceable administrative audit events.
    """
    jobs = db.query(IngestionJob).order_by(IngestionJob.id.desc()).limit(limit).all()
    logs = []
    for j in jobs:
        logs.append({
            "id": j.id,
            "timestamp": j.completed_at.isoformat() if j.completed_at else (j.started_at.isoformat() if j.started_at else None),
            "actor": f"system:{j.provider}",
            "action": f"INGEST_{j.entity_type.upper()}",
            "resource": f"IngestionJob#{j.id}",
            "records_processed": j.records_processed,
            "status": j.status.value if hasattr(j.status, "value") else str(j.status),
            "error_message": j.error_message,
        })
    return logs


# --- Ingestion Execution Triggers ---

@router.post("/all/{provider}")
@router.post("/ingest/all/{provider}")
async def trigger_all_ingestion(
    provider: str,
    background_tasks: BackgroundTasks,
    sync: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    """
    Executes a complete coordinated ingestion pipeline across drivers,
    meetings, sessions, results, laps, stints, pit stops, telemetry,
    race control, and weather.
    """
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    if sync:
        results = await pipeline.run_full_ingestion()
        return {"message": f"Full ingestion completed for provider {provider}", "results": results}
    background_tasks.add_task(pipeline.run_full_ingestion)
    return {"message": f"Full ingestion scheduled for provider {provider}"}


@router.post("/drivers/{provider}")
@router.post("/ingest/drivers/{provider}")
async def trigger_driver_ingestion(
    provider: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    background_tasks.add_task(_run_driver_pipeline, db, provider)
    return {"message": f"Ingestion job scheduled for provider {provider}"}


@router.post("/meetings/{provider}")
@router.post("/ingest/meetings/{provider}")
async def trigger_meeting_ingestion(
    provider: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_meeting_ingestion)
    return {"message": f"Meeting ingestion scheduled for provider {provider}"}


@router.post("/sessions/{provider}")
@router.post("/ingest/sessions/{provider}")
async def trigger_session_ingestion(
    provider: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_session_ingestion)
    return {"message": f"Session ingestion scheduled for provider {provider}"}


@router.post("/results/{provider}")
@router.post("/ingest/results/{provider}")
async def trigger_result_ingestion(
    provider: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_result_ingestion)
    return {"message": f"Result ingestion scheduled for provider {provider}"}


@router.post("/laps/{provider}/{session_source_id}")
@router.post("/ingest/laps/{provider}/{session_source_id}")
async def trigger_lap_ingestion(
    provider: str,
    session_source_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_lap_ingestion, session_source_id)
    return {"message": f"Lap ingestion scheduled for {session_source_id}"}


@router.post("/stints/{provider}/{session_source_id}")
@router.post("/ingest/stints/{provider}/{session_source_id}")
async def trigger_stint_ingestion(
    provider: str,
    session_source_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_stint_ingestion, session_source_id)
    return {"message": f"Stint ingestion scheduled for {session_source_id}"}


@router.post("/pit-stops/{provider}/{session_source_id}")
@router.post("/ingest/pit-stops/{provider}/{session_source_id}")
async def trigger_pit_stop_ingestion(
    provider: str,
    session_source_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_pit_stop_ingestion, session_source_id)
    return {"message": f"Pit stop ingestion scheduled for {session_source_id}"}


@router.post("/telemetry/{provider}/{session_source_id}")
@router.post("/ingest/telemetry/{provider}/{session_source_id}")
async def trigger_telemetry_ingestion(
    provider: str,
    session_source_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_telemetry_ingestion, session_source_id)
    return {"message": f"Telemetry ingestion scheduled for {session_source_id}"}


@router.post("/weather/{provider}/{session_source_id}")
@router.post("/ingest/weather/{provider}/{session_source_id}")
async def trigger_weather_ingestion(
    provider: str,
    session_source_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_weather_ingestion, session_source_id)
    return {"message": f"Weather ingestion scheduled for {session_source_id}"}


@router.post("/race-control/{provider}/{session_source_id}")
@router.post("/ingest/race-control/{provider}/{session_source_id}")
async def trigger_race_control_ingestion(
    provider: str,
    session_source_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_superuser)
):
    if provider not in ["openf1", "demo"]:
        raise HTTPException(status_code=400, detail="Invalid provider")
    pipeline = IngestionPipeline(db=db, provider_name=provider)
    background_tasks.add_task(pipeline.run_race_control_ingestion, session_source_id)
    return {"message": f"Race control ingestion scheduled for {session_source_id}"}
