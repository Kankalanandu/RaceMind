from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.repositories.core import circuit_repo
from src.repositories.event import race_repo, session_repo

router = APIRouter(prefix="/events", tags=["events"])


@router.get("/summary")
async def get_summary(db: Session = Depends(get_db)):
    from src.models.core import Circuit, Constructor, Driver, Season
    from src.models.event import Race
    from src.models.event import Session as RaceSession
    from src.models.result import RaceResult
    from src.models.telemetry import (
        Lap,
        PitStop,
        Stint,
        TelemetryRecord,
        WeatherObservation,
    )

    latest_race = db.query(Race).order_by(Race.date.desc()).first()
    latest_session = db.query(RaceSession).order_by(RaceSession.id.desc()).first()

    return {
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
        "telemetry": db.query(TelemetryRecord).count(),
        "weather": db.query(WeatherObservation).count(),
        "weather_records": db.query(WeatherObservation).count(),
        "latest_race": {
            "id": latest_race.id,
            "name": latest_race.name,
            "date": latest_race.date.isoformat() if latest_race and latest_race.date else None,
            "round_number": latest_race.round_number if latest_race else None,
        } if latest_race else None,
        "latest_session": {
            "id": latest_session.id,
            "name": latest_session.name,
            "race_id": latest_session.race_id,
        } if latest_session else None,
    }


@router.get("/seasons")
async def get_seasons(
    championship_id: Optional[int] = Query(None),
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    from src.models.core import Season
    query = db.query(Season)
    if championship_id:
        query = query.filter(Season.championship_id == championship_id)
    return query.offset(skip).limit(limit).all()


@router.get("/circuits")
async def get_circuits(
    championship_id: Optional[int] = Query(None),
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    from src.models.core import Circuit, Season
    from src.models.event import Race
    query = db.query(Circuit)
    
    if championship_id:
        query = query.join(Race).join(Season).filter(Season.championship_id == championship_id).distinct()
        
    return query.offset(skip).limit(limit).all()


@router.get("/circuits/{circuit_id}")
async def get_circuit(circuit_id: int, db: Session = Depends(get_db)):
    from src.models.core import Driver
    from src.models.event import Race
    from src.models.event import Session as RaceSession
    from src.models.telemetry import Lap, PitStop, Stint

    circuit = circuit_repo.get(db, id=circuit_id)
    if not circuit:
        raise HTTPException(status_code=404, detail="Circuit not found")

    # Associated races
    races = db.query(Race).filter(Race.circuit_id == circuit.id).all()
    races_data = [
        {
            "id": r.id,
            "round_number": r.round_number,
            "name": r.name,
            "date": r.date.isoformat() if r.date else None,
            "season_year": r.season.year if r.season else None,
        }
        for r in races
    ]

    race_ids = [r.id for r in races]
    sessions = db.query(RaceSession).filter(RaceSession.race_id.in_(race_ids)).all() if race_ids else []

    # Derived Analytics
    fastest_lap = (
        db.query(Lap)
        .join(RaceSession, Lap.session_id == RaceSession.id)
        .filter(RaceSession.race_id.in_(race_ids), Lap.lap_duration.isnot(None), Lap.lap_duration > 0)
        .order_by(Lap.lap_duration.asc())
        .first()
    ) if race_ids else None

    lap_record = None
    if fastest_lap:
        driver = db.query(Driver).filter(Driver.id == fastest_lap.driver_id).first()
        lap_record = {
            "lap_duration": fastest_lap.lap_duration,
            "lap_number": fastest_lap.lap_number,
            "driver_id": fastest_lap.driver_id,
            "driver_code": driver.code if driver else None,
            "driver_name": f"{driver.first_name} {driver.last_name}" if driver else None,
        }

    avg_lap = (
        db.query(func.avg(Lap.lap_duration))
        .join(RaceSession, Lap.session_id == RaceSession.id)
        .filter(RaceSession.race_id.in_(race_ids), Lap.lap_duration.isnot(None), Lap.lap_duration > 0)
        .scalar()
    ) if race_ids else None

    total_laps = (
        db.query(func.count(Lap.id))
        .join(RaceSession, Lap.session_id == RaceSession.id)
        .filter(RaceSession.race_id.in_(race_ids))
        .scalar()
    ) if race_ids else 0

    pit_stats = (
        db.query(
            func.count(PitStop.id),
            func.avg(PitStop.pit_duration),
            func.avg(PitStop.lane_duration),
        )
        .join(RaceSession, PitStop.session_id == RaceSession.id)
        .filter(RaceSession.race_id.in_(race_ids))
        .first()
    ) if race_ids else (0, None, None)

    stint_rows = (
        db.query(Stint.compound, func.count(Stint.id))
        .join(RaceSession, Stint.session_id == RaceSession.id)
        .filter(RaceSession.race_id.in_(race_ids))
        .group_by(Stint.compound)
        .all()
    ) if race_ids else []

    return {
        # 1. Observed Data
        "id": circuit.id,
        "name": circuit.name,
        "location": circuit.location,
        "country": circuit.country,
        "length_meters": circuit.length_meters,
        "turns": None,  # Not recorded in canonical DB, strictly null
        "drs_zones": None,  # Not recorded in canonical DB, strictly null
        "elevation": None,  # Not recorded in canonical DB, strictly null
        "source": circuit.source,
        "data_quality_status": circuit.data_quality_status.value if circuit.data_quality_status else "VERIFIED",
        "races": races_data,
        "sessions_count": len(sessions),
        # 2. Derived Analytics
        "analytics": {
            "lap_record": lap_record,
            "average_race_lap": round(float(avg_lap), 3) if avg_lap else None,
            "total_laps_recorded": total_laps or 0,
            "pit_stops_count": pit_stats[0] if pit_stats else 0,
            "avg_pit_duration": round(float(pit_stats[1]), 2) if pit_stats and pit_stats[1] else None,
            "avg_lane_duration": round(float(pit_stats[2]), 2) if pit_stats and pit_stats[2] else None,
            "tyre_compounds": {compound: count for compound, count in stint_rows if compound},
        },
    }


@router.get("/constructors")
async def get_constructors(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    from src.models.core import Constructor
    return db.query(Constructor).offset(skip).limit(limit).all()


@router.get("/seasons/{season_id}/races")
async def get_races_for_season(season_id: int, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return race_repo.get_by_season(db, season_id=season_id, skip=skip, limit=limit)


@router.get("/races/{race_id}")
async def get_race(race_id: int, db: Session = Depends(get_db)):
    race = race_repo.get(db, id=race_id)
    if not race:
        raise HTTPException(status_code=404, detail="Race not found")
    return {
        "id": race.id,
        "season_id": race.season_id,
        "circuit_id": race.circuit_id,
        "round_number": race.round_number,
        "name": race.name,
        "date": race.date.isoformat() if race.date else None,
        "circuit": {
            "id": race.circuit.id,
            "name": race.circuit.name,
            "location": race.circuit.location,
            "country": race.circuit.country,
            "length_meters": race.circuit.length_meters,
        } if race.circuit else None,
    }


@router.get("/races/{race_id}/sessions")
async def get_sessions_for_race(race_id: int, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return session_repo.get_by_race(db, race_id=race_id, skip=skip, limit=limit)


@router.get("/sessions/{session_id}/results")
async def get_results_for_session(session_id: int, db: Session = Depends(get_db)):
    from src.models.result import RaceResult
    results = (
        db.query(RaceResult)
        .filter(RaceResult.session_id == session_id)
        .order_by(RaceResult.position.asc().nulls_last())
        .all()
    )

    response = []
    for r in results:
        response.append({
            "id": r.id,
            "position": r.position,
            "position_text": r.position_text,
            "points": r.points,
            "laps": r.laps,
            "status": r.status,
            "driver": {
                "id": r.driver.id,
                "code": r.driver.code,
                "first_name": r.driver.first_name,
                "last_name": r.driver.last_name,
            },
            "constructor": {
                "id": r.constructor.id,
                "name": r.constructor.name,
            } if r.constructor else None,
        })
    return response


@router.get("/sessions/{session_id}/laps")
async def get_laps_for_session(
    session_id: int,
    driver_id: Optional[int] = Query(None, description="Optional driver filter"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    from src.models.telemetry import Lap
    query = db.query(Lap).filter(Lap.session_id == session_id)
    if driver_id:
        query = query.filter(Lap.driver_id == driver_id)

    total_count = query.count()
    laps = query.order_by(Lap.lap_number.asc()).offset(skip).limit(limit).all()

    items = []
    for lp in laps:
        items.append({
            "id": lp.id,
            "driver_id": lp.driver_id,
            "driver_code": lp.driver.code if lp.driver else None,
            "lap_number": lp.lap_number,
            "lap_duration": lp.lap_duration,
            "sector_1_duration": lp.sector_1_duration,
            "sector_2_duration": lp.sector_2_duration,
            "sector_3_duration": lp.sector_3_duration,
            "is_pit_out_lap": lp.is_pit_out_lap,
        })

    return {
        "total": total_count,
        "skip": skip,
        "limit": limit,
        "items": items,
    }


@router.get("/sessions/{session_id}/stints")
async def get_stints_for_session(
    session_id: int,
    driver_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    from src.models.telemetry import Stint
    query = db.query(Stint).filter(Stint.session_id == session_id)
    if driver_id:
        query = query.filter(Stint.driver_id == driver_id)

    stints = query.order_by(Stint.stint_number.asc()).all()
    return [
        {
            "id": st.id,
            "driver_id": st.driver_id,
            "driver_code": st.driver.code if st.driver else None,
            "stint_number": st.stint_number,
            "compound": st.compound,
            "lap_start": st.lap_start,
            "lap_end": st.lap_end,
            "tyre_age_at_start": st.tyre_age_at_start,
        }
        for st in stints
    ]


@router.get("/sessions/{session_id}/pit-stops")
async def get_pit_stops_for_session(
    session_id: int,
    driver_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    from src.models.telemetry import PitStop
    query = db.query(PitStop).filter(PitStop.session_id == session_id)
    if driver_id:
        query = query.filter(PitStop.driver_id == driver_id)

    pit_stops = query.order_by(PitStop.lap_number.asc()).all()
    return [
        {
            "id": ps.id,
            "driver_id": ps.driver_id,
            "driver_code": ps.driver.code if ps.driver else None,
            "lap_number": ps.lap_number,
            "pit_duration": ps.pit_duration,
            "lane_duration": ps.lane_duration,
        }
        for ps in pit_stops
    ]


@router.get("/sessions/{session_id}/weather")
async def get_weather_for_session(session_id: int, db: Session = Depends(get_db)):
    from src.models.telemetry import WeatherObservation
    obs = (
        db.query(WeatherObservation)
        .filter(WeatherObservation.session_id == session_id)
        .order_by(WeatherObservation.timestamp.asc())
        .all()
    )
    return [
        {
            "id": w.id,
            "timestamp": w.timestamp.isoformat() if w.timestamp else None,
            "air_temperature": w.air_temperature,
            "track_temperature": w.track_temperature,
            "humidity": w.humidity,
            "pressure": w.pressure,
            "wind_speed": w.wind_speed,
            "wind_direction": w.wind_direction,
            "rainfall": w.rainfall,
        }
        for w in obs
    ]
