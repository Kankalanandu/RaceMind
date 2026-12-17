import logging
from typing import Any, Dict, List

from .base import ProviderAdapter

logger = logging.getLogger(__name__)

class WECAdapter(ProviderAdapter[Dict[str, Any]]):
    """
    Scaffold for WEC data ingestion.
    Currently no public WEC provider is available, so this implements the architectural
    interfaces but returns empty data without fabricating results.
    """
    @property
    def provider_name(self) -> str:
        return "wec_stub"
        
    @property
    def supported_championships(self) -> List[str]:
        return ["WEC"]
        
    @property
    def capabilities(self) -> List[str]:
        # WEC doesn't have public telemetry or strategy endpoints yet
        return ["results"]
        
    async def fetch_drivers(self) -> List[Dict[str, Any]]: return []
    def normalize_driver(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_meetings(self) -> List[Dict[str, Any]]: return []
    def normalize_meeting(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_sessions(self, meeting_key: str = None) -> List[Dict[str, Any]]: return []
    def normalize_session(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_results(self, session_key: str = None) -> List[Dict[str, Any]]: return []
    def normalize_result(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_laps(self, session_source_id: str) -> List[Dict[str, Any]]: return []
    def normalize_lap(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_stints(self, session_source_id: str) -> List[Dict[str, Any]]: return []
    def normalize_stint(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_pit_stops(self, session_source_id: str) -> List[Dict[str, Any]]: return []
    def normalize_pit_stop(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_telemetry(self, session_source_id: str, driver_source_id: str) -> List[Dict[str, Any]]: return []
    def normalize_telemetry(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_race_control(self, session_source_id: str) -> List[Dict[str, Any]]: return []
    def normalize_race_control(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
    async def fetch_weather(self, session_source_id: str) -> List[Dict[str, Any]]: return []
    def normalize_weather(self, raw_data: Dict[str, Any]) -> Dict[str, Any]: return {}
