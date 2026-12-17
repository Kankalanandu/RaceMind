import asyncio
import logging
import random
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional

import httpx
from dateutil import parser

from .base import ProviderAdapter

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS_CODES = {429, 503}


class OpenF1Adapter(ProviderAdapter[Dict[str, Any]]):
    def __init__(self, transport: Optional[httpx.AsyncBaseTransport] = None):
        self.base_url = "https://api.openf1.org/v1"
        self.timeout: float | httpx.Timeout = 30.0
        self.connect_timeout: float = 10.0
        self.max_retries: int = 3
        self.backoff_base: float = 0.5
        self.backoff_jitter: float = 0.25
        self.max_backoff: float = 30.0
        self._transport = transport

    def _build_timeout(self) -> httpx.Timeout:
        if isinstance(self.timeout, httpx.Timeout):
            return self.timeout
        read_timeout = float(self.timeout)
        connect_timeout = min(read_timeout, float(self.connect_timeout))
        return httpx.Timeout(timeout=read_timeout, connect=connect_timeout, read=read_timeout)

    def _compute_retry_delay(self, attempt: int, response: Optional[httpx.Response] = None) -> float:
        if response is not None and response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            if retry_after is not None:
                try:
                    return max(0.0, min(float(retry_after), self.max_backoff))
                except ValueError:
                    try:
                        retry_dt = parsedate_to_datetime(retry_after)
                        if retry_dt.tzinfo is None:
                            retry_dt = retry_dt.replace(tzinfo=timezone.utc)
                        delta = (retry_dt - datetime.now(timezone.utc)).total_seconds()
                        return max(0.0, min(delta, self.max_backoff))
                    except (TypeError, ValueError):
                        pass
        base_delay = min(self.max_backoff, self.backoff_base * (2**attempt))
        jitter = random.uniform(0.0, max(0.0, self.backoff_jitter))
        return min(self.max_backoff, base_delay + jitter)

    async def _request_json(
        self, path: str, params: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        url = f"{self.base_url}{path}"
        timeout = self._build_timeout()
        async with httpx.AsyncClient(timeout=timeout, transport=self._transport) as client:
            for attempt in range(self.max_retries + 1):
                try:
                    res = await client.get(url, params=params)
                except (httpx.TimeoutException, httpx.ConnectError) as exc:
                    if attempt >= self.max_retries:
                        raise
                    delay = self._compute_retry_delay(attempt)
                    logger.warning(
                        "OpenF1 transient error; retrying attempt=%d/%d path=%s error=%s delay=%.2fs",
                        attempt + 1,
                        self.max_retries,
                        path,
                        type(exc).__name__,
                        delay,
                    )
                    await asyncio.sleep(delay)
                    continue

                if res.status_code in _RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                    delay = self._compute_retry_delay(attempt, res)
                    logger.warning(
                        "OpenF1 retryable status; retrying attempt=%d/%d path=%s status=%d delay=%.2fs",
                        attempt + 1,
                        self.max_retries,
                        path,
                        res.status_code,
                        delay,
                    )
                    await asyncio.sleep(delay)
                    continue

                res.raise_for_status()
                payload = res.json()
                if not isinstance(payload, list):
                    raise ValueError(
                        f"OpenF1 invalid response shape for {path}: expected list, got {type(payload).__name__}"
                    )
                return payload

        raise RuntimeError(f"OpenF1 request exhausted retries for {path}")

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
        return await self._request_json("/drivers", params={"session_key": "latest"})
                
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
        return await self._request_json("/meetings", params={"year": 2024})
            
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
        params: Dict[str, Any] = {}
        if meeting_key:
            params["meeting_key"] = meeting_key
        else:
            params["year"] = 2024
        return await self._request_json("/sessions", params=params)

    def normalize_session(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "race_source_id": str(raw_data["meeting_key"]),
            "name": raw_data["session_name"],
            "start_time": parser.parse(raw_data["date_start"]) if raw_data.get("date_start") else None,
            "source": self.provider_name,
            "source_id": str(raw_data["session_key"])
        }

    async def fetch_results(self, session_key: str = None) -> List[Dict[str, Any]]:
        # OpenF1 does not expose a standalone race classification endpoint.
        return []

    def normalize_result(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        return {}

    # PHASE 7 ADDITIONS

    async def fetch_laps(self, session_source_id: str) -> List[Dict[str, Any]]:
        return await self._request_json("/laps", params={"session_key": session_source_id})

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
        return await self._request_json("/stints", params={"session_key": session_source_id})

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
        return await self._request_json("/pit", params={"session_key": session_source_id})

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
        return await self._request_json(
            "/car_data",
            params={"session_key": session_source_id, "driver_number": driver_source_id},
        )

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
        return await self._request_json("/race_control", params={"session_key": session_source_id})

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
        return await self._request_json("/weather", params={"session_key": session_source_id})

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

