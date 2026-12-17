"""
Data Quality Validation Engine for RaceMind Ingestion Pipeline.
Enforces domain rules for identity, chronological ordering, numeric sanity ranges,
and strict distinction between NULL and 0.
"""
from datetime import date, datetime
from typing import Any, Dict


class DataQualityError(ValueError):
    """Raised when incoming motorsport data violates canonical sanity invariants."""
    pass


class DataQualityValidator:
    """
    Validates normalized payloads before persisting to canonical database models.
    """

    @staticmethod
    def validate_driver(data: Dict[str, Any]) -> Dict[str, Any]:
        code = data.get("code")
        if not code or not isinstance(code, str) or len(code.strip()) == 0:
            raise DataQualityError("Driver code must be a non-empty string.")
        data["code"] = code.strip().upper()[:3]

        first_name = data.get("first_name")
        last_name = data.get("last_name")
        if not first_name or not last_name:
            raise DataQualityError("Driver first_name and last_name are required.")
        data["first_name"] = str(first_name).strip()
        data["last_name"] = str(last_name).strip()

        dob = data.get("date_of_birth")
        if dob and isinstance(dob, (date, datetime)):
            if dob.year < 1920 or (isinstance(dob, date) and dob > date.today()):
                raise DataQualityError(f"Driver date of birth {dob} is outside valid range.")

        return data

    @staticmethod
    def validate_meeting(data: Dict[str, Any]) -> Dict[str, Any]:
        season = data.get("season", {})
        year = season.get("year")
        if not year or not isinstance(year, int) or year < 1950 or year > 2050:
            raise DataQualityError(f"Season year {year} is invalid (must be between 1950 and 2050).")

        circuit = data.get("circuit", {})
        if not circuit.get("name"):
            raise DataQualityError("Circuit name cannot be empty.")

        race = data.get("race", {})
        if not race.get("name"):
            raise DataQualityError("Race name cannot be empty.")

        return data

    @staticmethod
    def validate_session(data: Dict[str, Any]) -> Dict[str, Any]:
        name = data.get("name")
        if not name or not isinstance(name, str):
            raise DataQualityError("Session name cannot be empty.")

        start_time = data.get("start_time")
        if start_time and not isinstance(start_time, (datetime, date)):
            raise DataQualityError("Session start_time must be a valid datetime.")

        return data

    @staticmethod
    def validate_result(data: Dict[str, Any]) -> Dict[str, Any]:
        position = data.get("position")
        if position is not None:
            if not isinstance(position, int) or position < 1 or position > 40:
                raise DataQualityError(f"Finishing position {position} is outside reasonable range [1, 40].")

        points = data.get("points")
        if points is not None and points < 0:
            raise DataQualityError("Points cannot be negative.")

        laps = data.get("laps")
        if laps is not None and laps < 0:
            raise DataQualityError("Laps completed cannot be negative.")

        return data

    @staticmethod
    def validate_lap(data: Dict[str, Any]) -> Dict[str, Any]:
        lap_num = data.get("lap_number")
        if lap_num is None or not isinstance(lap_num, int) or lap_num < 1:
            raise DataQualityError(f"Lap number {lap_num} must be a positive integer.")

        lap_duration = data.get("lap_duration")
        if lap_duration is not None:
            if lap_duration <= 0 or lap_duration < 45.0 or lap_duration > 600.0:
                raise DataQualityError(
                    f"Lap duration {lap_duration}s is physically impossible for F1 (valid: [45.0, 600.0])."
                )

        for s_idx in [1, 2, 3]:
            sec = data.get(f"sector_{s_idx}_duration")
            if sec is not None:
                if sec <= 0 or sec < 8.0 or sec > 200.0:
                    raise DataQualityError(
                        f"Sector {s_idx} duration {sec}s is outside valid range [8.0, 200.0]."
                    )

        return data

    @staticmethod
    def validate_stint(data: Dict[str, Any]) -> Dict[str, Any]:
        stint_num = data.get("stint_number")
        if stint_num is None or stint_num < 1:
            raise DataQualityError("Stint number must be >= 1.")

        lap_start = data.get("lap_start")
        lap_end = data.get("lap_end")
        if lap_start is not None and lap_end is not None and lap_start > lap_end:
            raise DataQualityError(f"Stint lap_start ({lap_start}) cannot exceed lap_end ({lap_end}).")

        compound = data.get("compound")
        valid_compounds = {
            "SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET", "UNKNOWN", "TEST_UNKNOWN"
        }
        if compound and compound.upper() not in valid_compounds:
            # Normalize unknown compounds rather than crash if non-standard label
            data["compound"] = "UNKNOWN"

        return data

    @staticmethod
    def validate_pit_stop(data: Dict[str, Any]) -> Dict[str, Any]:
        lap_num = data.get("lap_number")
        if lap_num is None or lap_num < 1:
            raise DataQualityError("Pit stop lap number must be >= 1.")

        pit_duration = data.get("pit_duration")
        if pit_duration is not None and (pit_duration < 1.0 or pit_duration > 120.0):
            raise DataQualityError(f"Pit stop stationary duration {pit_duration}s is outside sensible range.")

        lane_duration = data.get("lane_duration")
        if lane_duration is not None and (lane_duration < 8.0 or lane_duration > 200.0):
            raise DataQualityError(f"Pit lane duration {lane_duration}s is outside sensible range.")

        return data

    @staticmethod
    def validate_telemetry(data: Dict[str, Any]) -> Dict[str, Any]:
        speed = data.get("speed")
        if speed is not None and (speed < 0 or speed > 420):
            raise DataQualityError(f"Speed {speed} km/h is outside valid vehicle envelope [0, 420].")

        throttle = data.get("throttle")
        if throttle is not None and (throttle < 0 or throttle > 100):
            raise DataQualityError(f"Throttle {throttle}% must be in [0, 100].")

        brake = data.get("brake")
        if brake is not None and (brake < 0 or brake > 100):
            raise DataQualityError(f"Brake {brake}% must be in [0, 100].")

        rpm = data.get("rpm")
        if rpm is not None and (rpm < 0 or rpm > 20000):
            raise DataQualityError(f"Engine RPM {rpm} is outside valid engine envelope.")

        gear = data.get("gear")
        if gear is not None and (gear < 0 or gear > 8):
            raise DataQualityError(f"Gear {gear} must be in range [0, 8].")

        return data

    @staticmethod
    def validate_weather(data: Dict[str, Any]) -> Dict[str, Any]:
        air_temp = data.get("air_temperature")
        if air_temp is not None and (air_temp < -20.0 or air_temp > 70.0):
            raise DataQualityError(f"Air temperature {air_temp}°C is outside valid meteorological range.")

        track_temp = data.get("track_temperature")
        if track_temp is not None and (track_temp < -15.0 or track_temp > 90.0):
            raise DataQualityError(f"Track temperature {track_temp}°C is outside valid range.")

        humidity = data.get("humidity")
        if humidity is not None and (humidity < 0.0 or humidity > 100.0):
            raise DataQualityError(f"Humidity {humidity}% must be in [0, 100].")

        return data
