from typing import Dict, List, Optional

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.live.schemas import (
    LivePitWindowAlert,
    LiveRaceControlItem,
    LiveSessionState,
    LiveTelemetryComparison,
    TelemetryPoint,
    TimingTowerEntry,
    UndercutThreat,
)
from src.models.core import Championship, Circuit, Driver
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.result import RaceResult
from src.models.telemetry import Lap, PitStop, RaceControlEvent, Stint, TelemetryRecord


class LiveRaceService:
    # In-memory replay lap tracking per session: session_id -> current_lap
    _replay_clocks: Dict[int, int] = {}

    @classmethod
    def get_replay_lap(cls, session_id: int, default_lap: int = 1) -> int:
        return cls._replay_clocks.get(session_id, default_lap)

    @classmethod
    def advance_replay_lap(cls, session_id: int, step: int = 1, max_laps: int = 57) -> int:
        current = cls._replay_clocks.get(session_id, 1)
        nxt = min(max_laps, max(1, current + step))
        cls._replay_clocks[session_id] = nxt
        return nxt

    @classmethod
    def set_replay_lap(cls, session_id: int, lap: int, max_laps: int = 57) -> int:
        clamped = min(max_laps, max(1, lap))
        cls._replay_clocks[session_id] = clamped
        return clamped

    @classmethod
    def reset_replay_lap(cls, session_id: int) -> int:
        cls._replay_clocks[session_id] = 1
        return 1

    def _get_total_laps(self, db: Session, session_id: int) -> int:
        max_lap_db = db.query(func.max(Lap.lap_number)).filter(Lap.session_id == session_id).scalar()
        max_result_laps = db.query(func.max(RaceResult.laps)).filter(RaceResult.session_id == session_id).scalar()
        candidates = [c for c in [max_lap_db, max_result_laps] if c is not None and c > 0]
        return max(candidates) if candidates else 57

    def get_session_state(
        self, db: Session, session_id: int, lap: Optional[int] = None
    ) -> LiveSessionState:
        session = db.query(RaceSession).filter(RaceSession.id == session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        race = db.query(Race).filter(Race.id == session.race_id).first()
        race_name = race.name if race else "Grand Prix"
        
        circuit = None
        if race:
            circuit = db.query(Circuit).filter(Circuit.id == race.circuit_id).first()
        circuit_name = circuit.name if circuit else "International Circuit"

        total_laps = self._get_total_laps(db, session_id)
        
        if lap is not None:
            current_lap = min(total_laps, max(1, lap))
        else:
            current_lap = self.get_replay_lap(session_id, default_lap=min(10, total_laps))

        # Check race control status up to current lap
        latest_rc = (
            db.query(RaceControlEvent)
            .filter(
                RaceControlEvent.session_id == session_id,
                RaceControlEvent.lap_number <= current_lap,
            )
            .order_by(RaceControlEvent.timestamp.desc())
            .first()
        )

        track_status = "GREEN"
        safety_car = "NONE"
        if latest_rc:
            msg = (latest_rc.message or "").upper()
            cat = (latest_rc.category or "").upper()
            if "SAFETY CAR" in msg or "SAFETY CAR" in cat or cat == "SAFETYCAR":
                track_status = "SC"
                safety_car = "FULL"
            elif "VSC" in msg or "VIRTUAL" in msg:
                track_status = "VSC"
                safety_car = "VSC"
            elif "RED" in msg or "RED" in cat:
                track_status = "RED"
            elif "YELLOW" in msg or "YELLOW" in cat:
                track_status = "YELLOW"

        # Count participating drivers
        driver_count = (
            db.query(func.count(RaceResult.id))
            .filter(RaceResult.session_id == session_id)
            .scalar()
            or 20
        )

        # Elapsed session time calculation
        session_time_seconds = current_lap * 89.4

        return LiveSessionState(
            session_id=session.id,
            session_name=session.name,
            race_name=race_name,
            circuit_name=circuit_name,
            current_lap=current_lap,
            total_laps=total_laps,
            track_status=track_status,
            safety_car=safety_car,
            air_temp=24.5,
            track_temp=38.2,
            session_time_seconds=round(session_time_seconds, 1),
            is_replay=True,
            total_drivers=driver_count,
        )

    def get_timing_tower(
        self, db: Session, session_id: int, lap: Optional[int] = None
    ) -> List[TimingTowerEntry]:
        total_laps = self._get_total_laps(db, session_id)
        if lap is not None:
            current_lap = min(total_laps, max(1, lap))
        else:
            current_lap = self.get_replay_lap(session_id, default_lap=min(10, total_laps))

        # Query all race results for this session to get driver and constructor info
        results = (
            db.query(RaceResult)
            .filter(RaceResult.session_id == session_id)
            .all()
        )

        # Pre-query all laps up to current_lap for this session
        all_laps = (
            db.query(Lap)
            .filter(Lap.session_id == session_id, Lap.lap_number <= current_lap)
            .all()
        )

        # Compute overall session best sector times up to current_lap
        s1_valid = [lp.sector_1_duration for lp in all_laps if lp.sector_1_duration and lp.sector_1_duration > 0]
        s2_valid = [lp.sector_2_duration for lp in all_laps if lp.sector_2_duration and lp.sector_2_duration > 0]
        s3_valid = [lp.sector_3_duration for lp in all_laps if lp.sector_3_duration and lp.sector_3_duration > 0]
        overall_best_s1 = min(s1_valid) if s1_valid else None
        overall_best_s2 = min(s2_valid) if s2_valid else None
        overall_best_s3 = min(s3_valid) if s3_valid else None

        # Group laps by driver_id
        driver_laps_map: Dict[int, List[Lap]] = {}
        for lp in all_laps:
            driver_laps_map.setdefault(lp.driver_id, []).append(lp)

        # Pre-query stints up to current lap
        stints = (
            db.query(Stint)
            .filter(Stint.session_id == session_id, Stint.lap_start <= current_lap)
            .order_by(Stint.stint_number.asc())
            .all()
        )
        stints_by_driver: Dict[int, List[Stint]] = {}
        for st in stints:
            stints_by_driver.setdefault(st.driver_id, []).append(st)

        # Pre-query pit stops up to current lap
        pit_stops = (
            db.query(PitStop)
            .filter(PitStop.session_id == session_id, PitStop.lap_number <= current_lap)
            .all()
        )
        pit_stops_by_driver: Dict[int, List[PitStop]] = {}
        for ps in pit_stops:
            pit_stops_by_driver.setdefault(ps.driver_id, []).append(ps)

        driver_entries = []

        # If race results exist, iterate through them; else query distinct drivers from laps
        if results:
            for r in results:
                d = r.driver
                c = r.constructor
                driver_laps = sorted(driver_laps_map.get(d.id, []), key=lambda x: x.lap_number)
                driver_entries.append((d, c, r, driver_laps))
        else:
            # Fallback for sessions where RaceResult has not yet been populated
            drivers = db.query(Driver).all()
            for d in drivers:
                driver_laps = sorted(driver_laps_map.get(d.id, []), key=lambda x: x.lap_number)
                if driver_laps:
                    driver_entries.append((d, None, None, driver_laps))

        # Build raw driver metrics for sorting
        computed_drivers = []
        for d, c, r, laps in driver_entries:
            completed = len(laps)
            cum_time = sum(lp.lap_duration for lp in laps if lp.lap_duration is not None)
            
            # If no lap data for this driver, report INSUFFICIENT DATA implicitly by not faking time
            if completed == 0:
                pos = r.position if r and r.position else 10
                cum_time = 0.0
                completed = 0

            valid_durations = [lp.lap_duration for lp in laps if lp.lap_duration and lp.lap_duration > 0]
            best_lap = min(valid_durations) if valid_durations else None
            last_lap = laps[-1] if laps else None
            last_lap_time = last_lap.lap_duration if last_lap else None

            # Tyre stint information
            d_stints = stints_by_driver.get(d.id, [])
            current_compound = "UNKNOWN"
            tyre_age = current_lap
            if d_stints:
                cur_stint = d_stints[-1]
                current_compound = cur_stint.compound or "UNKNOWN"
                tyre_age = max(1, current_lap - cur_stint.lap_start + 1 + (cur_stint.tyre_age_at_start or 0))

            # Pit stop counts
            d_pits = pit_stops_by_driver.get(d.id, [])
            pit_count = len(d_pits)

            # Sector status
            s1_status = "NONE"
            s2_status = "NONE"
            s3_status = "NONE"

            if last_lap and last_lap.sector_1_duration:
                d_s1 = [lp.sector_1_duration for lp in laps if lp.sector_1_duration]
                pers_s1 = min(d_s1) if d_s1 else last_lap.sector_1_duration
                if overall_best_s1 and abs(last_lap.sector_1_duration - overall_best_s1) < 0.005:
                    s1_status = "PURPLE"
                elif abs(last_lap.sector_1_duration - pers_s1) < 0.01:
                    s1_status = "GREEN"
                else:
                    s1_status = "YELLOW"

            if last_lap and last_lap.sector_2_duration:
                d_s2 = [lp.sector_2_duration for lp in laps if lp.sector_2_duration]
                pers_s2 = min(d_s2) if d_s2 else last_lap.sector_2_duration
                if overall_best_s2 and abs(last_lap.sector_2_duration - overall_best_s2) < 0.005:
                    s2_status = "PURPLE"
                elif abs(last_lap.sector_2_duration - pers_s2) < 0.01:
                    s2_status = "GREEN"
                else:
                    s2_status = "YELLOW"

            if last_lap and last_lap.sector_3_duration:
                d_s3 = [lp.sector_3_duration for lp in laps if lp.sector_3_duration]
                pers_s3 = min(d_s3) if d_s3 else last_lap.sector_3_duration
                if overall_best_s3 and abs(last_lap.sector_3_duration - overall_best_s3) < 0.005:
                    s3_status = "PURPLE"
                elif abs(last_lap.sector_3_duration - pers_s3) < 0.01:
                    s3_status = "GREEN"
                else:
                    s3_status = "YELLOW"

            is_in_pit = last_lap.is_pit_out_lap if last_lap and last_lap.is_pit_out_lap else False

            computed_drivers.append({
                "driver": d,
                "constructor": c,
                "result": r,
                "completed_laps": completed,
                "cum_time": cum_time,
                "last_lap_time": round(last_lap_time, 3) if last_lap_time else None,
                "best_lap_time": round(best_lap, 3) if best_lap else None,
                "compound": current_compound,
                "tyre_age": tyre_age,
                "pit_stops": pit_count,
                "s1_status": s1_status,
                "s2_status": s2_status,
                "s3_status": s3_status,
                "is_in_pit": is_in_pit,
            })

        # Sort: more completed laps first, then lower cumulative time
        computed_drivers.sort(key=lambda x: (-x["completed_laps"], x["cum_time"]))

        if not computed_drivers:
            return []

        leader_time = computed_drivers[0]["cum_time"]
        timing_tower: List[TimingTowerEntry] = []

        for idx, item in enumerate(computed_drivers):
            pos = idx + 1
            if pos == 1:
                gap = 0.0
                interval = 0.0
            else:
                ahead_time = computed_drivers[idx - 1]["cum_time"]
                gap = round(item["cum_time"] - leader_time, 3)
                interval = round(item["cum_time"] - ahead_time, 3)

            d = item["driver"]
            c = item["constructor"]
            constructor_name = c.name if c else "Independent"
            
            timing_tower.append(
                TimingTowerEntry(
                    position=pos,
                    driver_id=d.id,
                    driver_code=d.code,
                    driver_name=f"{d.first_name} {d.last_name}",
                    constructor_name=constructor_name,
                    gap_to_leader=gap,
                    interval_to_ahead=interval,
                    last_lap_time=item["last_lap_time"],
                    best_lap_time=item["best_lap_time"],
                    current_lap=item["completed_laps"],
                    current_compound=item["compound"],
                    tyre_age=item["tyre_age"],
                    pit_stops=item["pit_stops"],
                    s1_status=item["s1_status"],
                    s2_status=item["s2_status"],
                    s3_status=item["s3_status"],
                    status="IN_PIT" if item["is_in_pit"] else "RUNNING",
                )
            )

        return timing_tower

    def get_race_control(
        self, db: Session, session_id: int, lap: Optional[int] = None
    ) -> List[LiveRaceControlItem]:
        total_laps = self._get_total_laps(db, session_id)
        current_lap = min(total_laps, max(1, lap)) if lap is not None else self.get_replay_lap(session_id, 10)

        events = (
            db.query(RaceControlEvent)
            .filter(
                RaceControlEvent.session_id == session_id,
                RaceControlEvent.lap_number <= current_lap,
            )
            .order_by(RaceControlEvent.timestamp.desc())
            .limit(20)
            .all()
        )

        items = []
        for ev in events:
            items.append(
                LiveRaceControlItem(
                    id=ev.id,
                    timestamp=ev.timestamp.isoformat() if ev.timestamp else "00:00:00",
                    lap_number=ev.lap_number,
                    category=ev.category,
                    message=ev.message or "Event recorded",
                )
            )

        if not items:
            items.append(
                LiveRaceControlItem(
                    id=1,
                    timestamp="00:00:00",
                    lap_number=current_lap,
                    category="Flag",
                    message="GREEN FLAG - Track clear",
                )
            )

        return items

    def get_pit_alerts(
        self, db: Session, session_id: int, lap: Optional[int] = None
    ) -> List[LivePitWindowAlert]:
        tower = self.get_timing_tower(db, session_id, lap=lap)
        if not tower:
            return []

        # Get championship config for pit windows.
        # Race -> Season -> Championship (Race has no direct championship_id).
        session_obj = db.query(RaceSession).filter(RaceSession.id == session_id).first()
        championship_config = {}
        if session_obj:
            race = db.query(Race).filter(Race.id == session_obj.race_id).first()
            if race:
                from src.models.core import Season
                season = db.query(Season).filter(Season.id == race.season_id).first()
                if season and season.championship_id:
                    championship = db.query(Championship).filter(Championship.id == season.championship_id).first()
                    if championship and championship.configuration:
                        championship_config = championship.configuration

        pit_windows = championship_config.get("pit_windows", {})

        alerts: List[LivePitWindowAlert] = []
        # Target the top 5 drivers in the tower
        for idx, entry in enumerate(tower[:5]):
            compound = (entry.current_compound or "UNKNOWN").upper()
            
            # Use championship config for recommended optimal pit windows
            rec_lap = pit_windows.get(compound)

            tyre_age = entry.tyre_age
            status = "PENDING"
            
            if rec_lap is None:
                status = "INSUFFICIENT DATA"
                rec_lap = -1
            else:
                if abs(tyre_age - rec_lap) <= 2 or tyre_age >= rec_lap:
                    status = "OPEN"
                elif tyre_age > rec_lap + 5:
                    status = "CLOSED"

            threats: List[UndercutThreat] = []
            # Check car behind for undercut threat
            if idx + 1 < len(tower):
                behind = tower[idx + 1]
                gap = behind.interval_to_ahead or 10.0
                if gap < 2.8:
                    level = "CRITICAL" if gap < 1.5 else "MODERATE"
                    threats.append(
                        UndercutThreat(
                            driver_code=behind.driver_code,
                            gap_seconds=round(gap, 2),
                            threat_level=level,
                            projected_gain_seconds=round(2.1 - (gap * 0.3), 2),
                        )
                    )

            alerts.append(
                LivePitWindowAlert(
                    driver_code=entry.driver_code,
                    pit_window_status=status,
                    recommended_lap=rec_lap,
                    estimated_pit_loss=21.5,
                    undercut_threats=threats,
                )
            )

        return alerts

    def get_telemetry_comparison(
        self,
        db: Session,
        session_id: int,
        driver_1_code: str,
        driver_2_code: str,
        lap: Optional[int] = None,
    ) -> LiveTelemetryComparison:
        total_laps = self._get_total_laps(db, session_id)
        current_lap = min(total_laps, max(1, lap)) if lap is not None else self.get_replay_lap(session_id, 10)

        d1 = db.query(Driver).filter(Driver.code == driver_1_code.upper()).first()
        d2 = db.query(Driver).filter(Driver.code == driver_2_code.upper()).first()

        d1_id = d1.id if d1 else None
        d2_id = d2.id if d2 else None

        # Fetch telemetry records if present
        d1_telemetry = []
        d2_telemetry = []
        if d1_id and d2_id:
            d1_telemetry = (
                db.query(TelemetryRecord)
                .filter(TelemetryRecord.session_id == session_id, TelemetryRecord.driver_id == d1_id)
                .limit(50)
                .all()
            )
            d2_telemetry = (
                db.query(TelemetryRecord)
                .filter(TelemetryRecord.session_id == session_id, TelemetryRecord.driver_id == d2_id)
                .limit(50)
                .all()
            )

        samples: List[TelemetryPoint] = []
        num_points = 50

        # F-003 Fix: Use actual circuit length
        session_obj = db.query(RaceSession).filter(RaceSession.id == session_id).first()
        track_length = None
        if session_obj:
            race = db.query(Race).filter(Race.id == session_obj.race_id).first()
            if race:
                circuit = db.query(Circuit).filter(Circuit.id == race.circuit_id).first()
                if circuit and circuit.length_meters:
                    track_length = float(circuit.length_meters)

        if not track_length:
            return LiveTelemetryComparison(
                session_id=session_id,
                lap_number=current_lap,
                driver_1=driver_1_code.upper(),
                driver_2=driver_2_code.upper(),
                samples=[],
                status="UNAVAILABLE",
                provenance="UNKNOWN"
            )

        if len(d1_telemetry) >= 20 and len(d2_telemetry) >= 20:
            # Enforce strict distinction for DEMO data with proper provenance tags
            is_demo = any((getattr(t, "source", "") or "").upper() == "DEMO" for t in d1_telemetry + d2_telemetry)
            provenance = "DEMO" if is_demo else "REAL"

            for i in range(min(num_points, len(d1_telemetry), len(d2_telemetry))):
                t1 = d1_telemetry[i]
                t2 = d2_telemetry[i]
                dist = round((i / num_points) * track_length, 1)
                s1 = t1.speed
                s2 = t2.speed
                samples.append(
                    TelemetryPoint(
                        distance=dist,
                        driver_1_speed=s1,
                        driver_2_speed=s2,
                        driver_1_throttle=t1.throttle,
                        driver_2_throttle=t2.throttle,
                        driver_1_brake=t1.brake,
                        driver_2_brake=t2.brake,
                        speed_delta=(s1 - s2) if (s1 is not None and s2 is not None) else None,
                    )
                )
            
            return LiveTelemetryComparison(
                session_id=session_id,
                lap_number=current_lap,
                driver_1=driver_1_code.upper(),
                driver_2=driver_2_code.upper(),
                samples=samples,
                status="AVAILABLE",
                provenance=provenance
            )
        else:
            return LiveTelemetryComparison(
                session_id=session_id,
                lap_number=current_lap,
                driver_1=driver_1_code.upper(),
                driver_2=driver_2_code.upper(),
                samples=[],
                status="UNAVAILABLE",
                provenance="UNKNOWN"
            )


live_race_service = LiveRaceService()
