import logging
from typing import Any, Dict, List

import httpx
from dateutil import parser

from .base import ProviderAdapter

logger = logging.getLogger(__name__)

class OpenF1Adapter(ProviderAdapter[Dict[str, Any]]):
    def __init__(self):
        self.base_url = "https://api.openf1.org/v1"
        self.timeout = 30.0

    @property
    def provider_name(self) -> str:
        return "openf1"
        
    @property
    def supported_championships(self) -> List[str]:
        return ["Formula 1"]
        
    @property
    def capabilities(self) -> List[str]:
        return ["telemetry", "strategy", "live_timing", "weather"]
        
    async def fetch_drivers(self) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            res = await client.get(f"{self.base_url}/drivers", params={"session_key": "latest"})
            res.raise_for_status()
            return res.json()
                
    def normalize_driver(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        code = raw_data.get("name_acronym")
        if not code:
            code = str(raw_data.get("driver_number", "UNK"))
        return {
            "code": code[:3],
            "first_name": raw_data.get("first_name", "Unknown"),
            "last_name": raw_data.get("last_name", "Unknown"),
            "nationality": None,
            "source": self.provider_name,
            "source_id": str(raw_data.get("driver_number", ""))
        }

    async def fetch_meetings(self) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            res = await client.get(f"{self.base_url}/meetings", params={"year": 2024}) # Limit to 2024 for safety
            res.raise_for_status()
            return res.json()
            
    def normalize_meeting(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        dt = parser.parse(raw_data["date_start"])
        return {
            "season": {"year": raw_data["year"], "source": self.provider_name, "source_id": str(raw_data["year"])},
            "circuit": {"name": raw_data["circuit_short_name"], "source": self.provider_name, "source_id": str(raw_data["circuit_key"])},
            "race": {
                "round_number": raw_data.get("meeting_key", 0), # Fallback mapping
                "name": raw_data["meeting_name"],
                "date": dt.date(),
                "source": self.provider_name,
                "source_id": str(raw_data["meeting_key"])
            }
        }

    async def fetch_sessions(self, meeting_key: str = None) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            params = {}
            if meeting_key:
                params["meeting_key"] = meeting_key
            else:
                params["year"] = 2024
            res = await client.get(f"{self.base_url}/sessions", params=params)
            res.raise_for_status()
            return res.json()

    def normalize_session(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "race_source_id": str(raw_data["meeting_key"]),
            "name": raw_data["session_name"],
            "start_time": parser.parse(raw_data["date_start"]) if raw_data.get("date_start") else None,
            "source": self.provider_name,
            "source_id": str(raw_data["session_key"])
        }

    async def fetch_results(self, session_key: str = None) -> List[Dict[str, Any]]:
        # OpenF1 doesn't have a direct "race results" endpoint in the same way, but let's mock it or use dummy if empty
        return []

    def normalize_result(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {}

    # PHASE 7 ADDITIONS

    async def fetch_laps(self, session_source_id: str) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            res = await client.get(f"{self.base_url}/laps", params={"session_key": session_source_id})
            res.raise_for_status()
            return res.json()

    def normalize_lap(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_source_id": str(raw_data["session_key"]),
            "driver_source_id": str(raw_data["driver_number"]),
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
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            res = await client.get(f"{self.base_url}/stints", params={"session_key": session_source_id})
            res.raise_for_status()
            return res.json()

    def normalize_stint(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_source_id": str(raw_data["session_key"]),
            "driver_source_id": str(raw_data["driver_number"]),
            "stint_number": raw_data.get("stint_number"),
            "compound": raw_data.get("compound"),
            "lap_start": raw_data.get("lap_start"),
            "lap_end": raw_data.get("lap_end"),
            "tyre_age_at_start": raw_data.get("tyre_age_at_start"),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{raw_data.get('driver_number')}_{raw_data.get('stint_number')}"
        }

    async def fetch_pit_stops(self, session_source_id: str) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            res = await client.get(f"{self.base_url}/pit", params={"session_key": session_source_id})
            res.raise_for_status()
            return res.json()

    def normalize_pit_stop(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_source_id": str(raw_data["session_key"]),
            "driver_source_id": str(raw_data["driver_number"]),
            "lap_number": raw_data.get("lap_number"),
            "pit_duration": raw_data.get("pit_duration"),
            "lane_duration": raw_data.get("lane_duration"),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{raw_data.get('driver_number')}_{raw_data.get('lap_number')}"
        }

    async def fetch_telemetry(self, session_source_id: str, driver_source_id: str) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            res = await client.get(f"{self.base_url}/car_data", params={"session_key": session_source_id, "driver_number": driver_source_id})
            res.raise_for_status()
            return res.json()

    def normalize_telemetry(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_source_id": str(raw_data["session_key"]),
            "driver_source_id": str(raw_data["driver_number"]),
            "timestamp": parser.parse(raw_data["date"]),
            "speed": raw_data.get("speed"),
            "throttle": raw_data.get("throttle"),
            "brake": raw_data.get("brake"),
            "rpm": raw_data.get("rpm"),
            "gear": raw_data.get("n_gear"),
            "drs": raw_data.get("drs"),
            "source": self.provider_name
        }

    async def fetch_race_control(self, session_source_id: str) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            res = await client.get(f"{self.base_url}/race_control", params={"session_key": session_source_id})
            res.raise_for_status()
            return res.json()

    def normalize_race_control(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        ts = None
        if raw_data.get("date"):
            ts = parser.parse(raw_data["date"])
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "timestamp": ts,
            "category": raw_data.get("category", "UNKNOWN"),
            "message": raw_data.get("message"),
            "lap_number": raw_data.get("lap_number"),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{ts.isoformat() if ts else 'unknown'}_{raw_data.get('category', '')}"
        }

    async def fetch_weather(self, session_source_id: str) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            res = await client.get(f"{self.base_url}/weather", params={"session_key": session_source_id})
            res.raise_for_status()
            return res.json()

    def normalize_weather(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        ts = parser.parse(raw_data["date"]) if raw_data.get("date") else None
        return {
            "session_source_id": str(raw_data.get("session_key")),
            "timestamp": ts,
            "air_temperature": raw_data.get("air_temperature"),
            "track_temperature": raw_data.get("track_temperature"),
            "humidity": raw_data.get("humidity"),
            "pressure": raw_data.get("pressure"),
            "wind_speed": raw_data.get("wind_speed"),
            "wind_direction": raw_data.get("wind_direction"),
            "rainfall": bool(raw_data.get("rainfall", 0) > 0),
            "source": self.provider_name,
            "source_id": f"{raw_data.get('session_key')}_{ts.isoformat() if ts else 'unknown'}",
        }

