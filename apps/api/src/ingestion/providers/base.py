from abc import ABC, abstractmethod
from typing import Any, Dict, Generic, List, TypeVar

T = TypeVar('T')

class ProviderAdapter(ABC, Generic[T]):
    """
    Base adapter for external data providers.
    Ensures that provider-specific logic is isolated.
    """
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Name of the provider (e.g., 'openf1')"""
        pass
        
    @property
    def supported_championships(self) -> List[str]:
        return []
        
    @property
    def capabilities(self) -> List[str]:
        return []

    @abstractmethod
    async def fetch_drivers(self) -> List[T]:
        """Fetch raw driver data from the provider"""
        pass
        
    @abstractmethod
    def normalize_driver(self, raw_data: T) -> Dict[str, Any]:
        pass
        
    @abstractmethod
    async def fetch_meetings(self) -> List[T]:
        pass
        
    @abstractmethod
    def normalize_meeting(self, raw_data: T) -> Dict[str, Any]:
        """Returns dict containing season, circuit, and race info"""
        pass
        
    @abstractmethod
    async def fetch_sessions(self, meeting_key: str = None) -> List[T]:
        pass
        
    @abstractmethod
    def normalize_session(self, raw_data: T) -> Dict[str, Any]:
        pass
        
    @abstractmethod
    async def fetch_results(self, session_key: str = None) -> List[T]:
        pass
        
    @abstractmethod
    def normalize_result(self, raw_data: T) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def fetch_laps(self, session_source_id: str) -> List[T]:
        pass

    @abstractmethod
    def normalize_lap(self, raw_data: T) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def fetch_stints(self, session_source_id: str) -> List[T]:
        pass

    @abstractmethod
    def normalize_stint(self, raw_data: T) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def fetch_pit_stops(self, session_source_id: str) -> List[T]:
        pass

    @abstractmethod
    def normalize_pit_stop(self, raw_data: T) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def fetch_telemetry(self, session_source_id: str, driver_source_id: str) -> List[T]:
        pass

    @abstractmethod
    def normalize_telemetry(self, raw_data: T) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def fetch_race_control(self, session_source_id: str) -> List[T]:
        pass

    @abstractmethod
    def normalize_race_control(self, raw_data: T) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def fetch_weather(self, session_source_id: str) -> List[T]:
        pass

    @abstractmethod
    def normalize_weather(self, raw_data: T) -> Dict[str, Any]:
        pass

