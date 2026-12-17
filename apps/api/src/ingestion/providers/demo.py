import json
import os
from typing import Any, Dict, List

from .base import ProviderAdapter


class DemoAdapter(ProviderAdapter[Dict[str, Any]]):
    """
    Demo adapter representing external data ingestion when live providers are unavailable.
    Provides legitimate historical F1 driver data, explicitly labelled.
    """
    @property
    def provider_name(self) -> str:
        return "demo"
        
    async def fetch_drivers(self) -> List[Dict[str, Any]]:
        # Simulate network delay and fetch from a local sample file representing real data
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "drivers.json")
        with open(demo_file, "r") as f:
            return json.load(f)
            
    def normalize_driver(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Convert Demo payload to Canonical Driver model dictionary"""
        return {
            "code": raw_data.get("code")[:3] if raw_data.get("code") else "UNK",
            "first_name": raw_data.get("first_name", "Unknown"),
            "last_name": raw_data.get("last_name", "Unknown"),
            "nationality": raw_data.get("nationality"),
            "source": self.provider_name,
            "source_id": str(raw_data.get("id", ""))
        }
    async def fetch_meetings(self) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "meetings.json")
        with open(demo_file, "r") as f:
            return json.load(f)

    def normalize_meeting(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Returns normalized dict with season, circuit, and race."""
        import datetime
        date_str = raw_data.get("date_start", "2024-01-01T00:00:00")
        try:
            date_obj = datetime.datetime.fromisoformat(date_str).date()
        except Exception:
            date_obj = datetime.date(2024, 1, 1)

        return {
            "season": {
                "year": raw_data.get("year", 2024),
                "url": None,
                "source": self.provider_name,
                "source_id": str(raw_data.get("year", 2024))
            },
            "circuit": {
                "name": raw_data.get("circuit_short_name", "Unknown"),
                "location": raw_data.get("location"),
                "country": raw_data.get("country_name"),
                "source": self.provider_name,
                "source_id": str(raw_data.get("circuit_key"))
            },
            "race": {
                "name": raw_data.get("meeting_name", "Unknown GP"),
                "round_number": raw_data.get("meeting_key"),  # Not strictly round_number but proxy
                "date": date_obj,
                "source": self.provider_name,
                "source_id": str(raw_data.get("meeting_key"))
            }
        }

    async def fetch_sessions(self, meeting_key: str = None) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "sessions.json")
        with open(demo_file, "r") as f:
            data = json.load(f)
            if meeting_key:
                return [d for d in data if str(d.get("meeting_key")) == str(meeting_key)]
            return data

    def normalize_session(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        import datetime
        date_str = raw_data.get("date_start")
        try:
            start_time = datetime.datetime.fromisoformat(date_str) if date_str else None
        except Exception:
            start_time = None
            
        return {
            "race_source_id": str(raw_data.get("meeting_key")),
            "name": raw_data.get("session_name", "Unknown"),
            "start_time": start_time,
            "source": self.provider_name,
            "source_id": str(raw_data.get("session_key"))
        }

    async def fetch_results(self, session_key: str = None) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "results.json")
        with open(demo_file, "r") as f:
            data = json.load(f)
            if session_key:
                return [d for d in data if str(d.get("session_key")) == str(session_key)]
            return data

    def normalize_result(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "driver_source_id": str(raw_data.get("driver_number")),
            "constructor_name": raw_data.get("constructor_name", "Unknown"),
            "position": raw_data.get("position"),
            "position_text": str(raw_data.get("position")) if raw_data.get("position") else "DNF",
            "points": float(raw_data.get("points", 0)),
            "laps": int(raw_data.get("laps", 0)),
            "status": raw_data.get("status", "Finished"),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{raw_data.get('driver_number')}"
        }

    async def fetch_laps(self, session_source_id: str) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "laps.json")
        if not os.path.exists(demo_file):
            return []
        with open(demo_file, "r") as f:
            data = json.load(f)
            return [d for d in data if str(d.get("session_key")) == str(session_source_id)]

    def normalize_lap(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "driver_source_id": str(raw_data.get("driver_number")),
            "lap_number": raw_data.get("lap_number"),
            "lap_duration": raw_data.get("lap_duration"),
            "sector_1_duration": raw_data.get("duration_sector_1"),
            "sector_2_duration": raw_data.get("duration_sector_2"),
            "sector_3_duration": raw_data.get("duration_sector_3"),
            "is_pit_out_lap": raw_data.get("is_pit_out_lap", False),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{raw_data.get('driver_number')}_{raw_data.get('lap_number')}"
        }

    async def fetch_stints(self, session_source_id: str) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "stints.json")
        if not os.path.exists(demo_file):
            return []
        with open(demo_file, "r") as f:
            data = json.load(f)
            return [d for d in data if str(d.get("session_key")) == str(session_source_id)]

    def normalize_stint(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "driver_source_id": str(raw_data.get("driver_number")),
            "stint_number": raw_data.get("stint_number"),
            "compound": raw_data.get("compound"),
            "lap_start": raw_data.get("lap_start"),
            "lap_end": raw_data.get("lap_end"),
            "tyre_age_at_start": raw_data.get("tyre_age_at_start", 0),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{raw_data.get('driver_number')}_{raw_data.get('stint_number')}"
        }

    async def fetch_pit_stops(self, session_source_id: str) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "pit_stops.json")
        if not os.path.exists(demo_file):
            return []
        with open(demo_file, "r") as f:
            data = json.load(f)
            return [d for d in data if str(d.get("session_key")) == str(session_source_id)]

    def normalize_pit_stop(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "driver_source_id": str(raw_data.get("driver_number")),
            "lap_number": raw_data.get("lap_number"),
            "pit_duration": raw_data.get("pit_duration"),
            "lane_duration": raw_data.get("lane_duration"),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{raw_data.get('driver_number')}_{raw_data.get('lap_number')}"
        }

    async def fetch_telemetry(self, session_source_id: str, driver_source_id: str) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "telemetry.json")
        if not os.path.exists(demo_file):
            return []
        with open(demo_file, "r") as f:
            data = json.load(f)
            return [
                d for d in data 
                if str(d.get("session_key")) == str(session_source_id) and str(d.get("driver_number")) == str(driver_source_id)
            ]

    def normalize_telemetry(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        import datetime
        dt = datetime.datetime.fromisoformat(raw_data["date"]) if raw_data.get("date") else None
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "driver_source_id": str(raw_data.get("driver_number")),
            "timestamp": dt,
            "speed": raw_data.get("speed"),
            "throttle": raw_data.get("throttle"),
            "brake": raw_data.get("brake"),
            "rpm": raw_data.get("rpm"),
            "gear": raw_data.get("n_gear"),
            "drs": raw_data.get("drs", 0),
            "source": self.provider_name
        }

    async def fetch_race_control(self, session_source_id: str) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "race_control.json")
        if not os.path.exists(demo_file):
            return []
        with open(demo_file, "r") as f:
            data = json.load(f)
            return [d for d in data if str(d.get("session_key")) == str(session_source_id)]

    def normalize_race_control(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        import datetime
        dt = datetime.datetime.fromisoformat(raw_data["date"]) if raw_data.get("date") else None
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "timestamp": dt,
            "category": raw_data.get("category", "Flag"),
            "message": raw_data.get("message"),
            "lap_number": raw_data.get("lap_number"),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{raw_data.get('date')}_{raw_data.get('category')}"
        }

    async def fetch_weather(self, session_source_id: str) -> List[Dict[str, Any]]:
        demo_file = os.path.join(os.path.dirname(__file__), "sample_data", "weather.json")
        if not os.path.exists(demo_file):
            return []
        with open(demo_file, "r") as f:
            data = json.load(f)
            return [d for d in data if str(d.get("session_key")) == str(session_source_id)]

    def normalize_weather(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        import datetime
        dt = datetime.datetime.fromisoformat(raw_data["date"]) if raw_data.get("date") else None
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "timestamp": dt,
            "air_temperature": raw_data.get("air_temperature"),
            "track_temperature": raw_data.get("track_temperature"),
            "humidity": raw_data.get("humidity"),
            "pressure": raw_data.get("pressure"),
            "wind_speed": raw_data.get("wind_speed"),
            "wind_direction": raw_data.get("wind_direction"),
            "rainfall": bool(raw_data.get("rainfall", 0) > 0),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{raw_data.get('date')}"
        }

