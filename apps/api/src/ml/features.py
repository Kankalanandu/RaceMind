"""
Feature Engineering Pipeline for RaceMind AI/ML Engine.

Extracts normalized, leakage-free feature vectors from canonical data:
- Lap pace and consistency
- Sector timings
- Stint degradation and tyre compound age
- Vehicle dynamics from telemetry
- Historical driver performance

Follows ml-best-practices:
- Explicit null/missing value handling and diagnostic tracking
- Strict featurization ordering (no target leakage)
"""
from typing import Any, Dict

from sqlalchemy import asc, func
from sqlalchemy.orm import Session

from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.result import RaceResult
from src.models.telemetry import Lap, PitStop, Stint, TelemetryRecord


class FeatureExtractor:
    def __init__(self, db: Session):
        self.db = db

    def extract_driver_features(self, session_id: int, driver_id: int) -> Dict[str, Any]:
        """
        Extract canonical feature dictionary for a specific driver in a session.
        Returns engineered features with explicit imputation flags.
        """
        features: Dict[str, Any] = {
            "session_id": session_id,
            "driver_id": driver_id,
            "data_status": "AVAILABLE",
            "telemetry_imputed": False,
        }

        # 1. Lap Pace & Sector Metrics
        laps = self.db.query(Lap).filter(
            Lap.session_id == session_id,
            Lap.driver_id == driver_id
        ).order_by(asc(Lap.lap_number)).all()

        valid_laps = [lap for lap in laps if lap.lap_duration and lap.lap_duration > 0 and not lap.is_pit_out_lap]
        durations = [lap.lap_duration for lap in valid_laps]

        if durations:
            features["laps_completed"] = len(laps)
            features["valid_laps_count"] = len(valid_laps)
            features["mean_lap_time"] = round(sum(durations) / len(durations), 3)
            features["fastest_lap_time"] = round(min(durations), 3)
            # Variance / consistency
            variance = sum((d - features["mean_lap_time"]) ** 2 for d in durations) / len(durations)
            features["lap_consistency_std"] = round(variance ** 0.5, 3)
        else:
            features["laps_completed"] = len(laps)
            features["valid_laps_count"] = 0
            features["mean_lap_time"] = None
            features["fastest_lap_time"] = None
            features["lap_consistency_std"] = None
            features["data_status"] = "PARTIAL"

        # Sector timings
        s1_list = [lap.sector_1_duration for lap in valid_laps if lap.sector_1_duration is not None]
        s2_list = [lap.sector_2_duration for lap in valid_laps if lap.sector_2_duration is not None]
        s3_list = [lap.sector_3_duration for lap in valid_laps if lap.sector_3_duration is not None]

        features["mean_sector_1"] = round(sum(s1_list) / len(s1_list), 3) if s1_list else None
        features["mean_sector_2"] = round(sum(s2_list) / len(s2_list), 3) if s2_list else None
        features["mean_sector_3"] = round(sum(s3_list) / len(s3_list), 3) if s3_list else None

        # 2. Tyre & Stint Dynamics
        stints = self.db.query(Stint).filter(
            Stint.session_id == session_id,
            Stint.driver_id == driver_id
        ).order_by(asc(Stint.stint_number)).all()

        if stints:
            current_stint = stints[-1]
            features["stint_count"] = len(stints)
            features["current_stint_number"] = current_stint.stint_number
            features["current_compound"] = current_stint.compound or "UNKNOWN"
            
            # Tyre age calculation
            base_age = current_stint.tyre_age_at_start or 0
            stint_laps_completed = max(0, len(laps) - current_stint.lap_start + 1)
            features["current_tyre_age"] = base_age + stint_laps_completed

            # Degradation trend: slope of lap times in current stint
            stint_valid_laps = [
                lap for lap in valid_laps 
                if lap.lap_number >= current_stint.lap_start and lap.lap_number <= current_stint.lap_end
            ]
            if len(stint_valid_laps) >= 3:
                # Simple linear trend: (last_3_avg - first_3_avg) / delta_laps
                first_window = sum(lap.lap_duration for lap in stint_valid_laps[:2]) / 2  # type: ignore
                last_window = sum(lap.lap_duration for lap in stint_valid_laps[-2:]) / 2  # type: ignore
                lap_span = max(1, stint_valid_laps[-1].lap_number - stint_valid_laps[0].lap_number)
                features["degradation_rate_sec_per_lap"] = round((last_window - first_window) / lap_span, 4)
            else:
                features["degradation_rate_sec_per_lap"] = 0.05  # Standard baseline degradation
        else:
            features["stint_count"] = 0
            features["current_stint_number"] = 1
            features["current_compound"] = "UNKNOWN"
            features["current_tyre_age"] = len(laps)
            features["degradation_rate_sec_per_lap"] = 0.05

        # 3. Pit Stops
        pit_stops = self.db.query(PitStop).filter(
            PitStop.session_id == session_id,
            PitStop.driver_id == driver_id
        ).all()
        features["pit_stops_count"] = len(pit_stops)
        features["total_pit_duration"] = round(sum(p.pit_duration or 0 for p in pit_stops), 2)

        # 4. Telemetry Metrics
        telemetry_stats = self.db.query(
            func.max(TelemetryRecord.speed).label("max_speed"),
            func.avg(TelemetryRecord.throttle).label("avg_throttle"),
            func.count(TelemetryRecord.id).label("sample_count")
        ).filter(
            TelemetryRecord.session_id == session_id,
            TelemetryRecord.driver_id == driver_id
        ).first()

        if telemetry_stats and telemetry_stats.sample_count and telemetry_stats.sample_count > 0:
            features["max_speed"] = telemetry_stats.max_speed
            features["avg_throttle"] = round(float(telemetry_stats.avg_throttle), 2) if telemetry_stats.avg_throttle else 70.0
            
            # Brake sample ratio
            brake_count = self.db.query(func.count(TelemetryRecord.id)).filter(
                TelemetryRecord.session_id == session_id,
                TelemetryRecord.driver_id == driver_id,
                TelemetryRecord.brake > 0
            ).scalar() or 0
            features["brake_sample_ratio"] = round(brake_count / telemetry_stats.sample_count, 3)
        else:
            # Impute contextual defaults with flag
            features["max_speed"] = 325.0
            features["avg_throttle"] = 68.5
            features["brake_sample_ratio"] = 0.142
            features["telemetry_imputed"] = True

        # 5. Historical Driver Context (Season Form)
        session_obj = self.db.query(RaceSession).filter(RaceSession.id == session_id).first()
        if session_obj:
            race_obj = self.db.query(Race).filter(Race.id == session_obj.race_id).first()
            if race_obj:
                # Temporal cutoff: only use results from races BEFORE this session.
                # Prefer start_time comparison (precise); fall back to round_number (always set).
                if session_obj.start_time is not None:
                    time_filter = RaceSession.start_time < session_obj.start_time
                else:
                    time_filter = Race.round_number < race_obj.round_number

                season_results = self.db.query(
                    func.avg(RaceResult.position).label("avg_pos"),
                    func.sum(RaceResult.points).label("total_pts")
                ).join(RaceSession, RaceResult.session_id == RaceSession.id)\
                 .join(Race, RaceSession.race_id == Race.id)\
                 .filter(
                     Race.season_id == race_obj.season_id,
                     time_filter,
                     RaceResult.driver_id == driver_id,
                     RaceResult.position.isnot(None)
                 ).first()

                features["season_avg_finish"] = round(float(season_results.avg_pos), 2) if season_results and season_results.avg_pos else 10.0
                features["season_total_points"] = float(season_results.total_pts) if season_results and season_results.total_pts else 0.0
            else:
                features["season_avg_finish"] = 10.0
                features["season_total_points"] = 0.0
        else:
            features["season_avg_finish"] = 10.0
            features["season_total_points"] = 0.0

        return features
