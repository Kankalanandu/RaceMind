from typing import Optional, List
from pydantic import Field, ConfigDict
import datetime
from .base import BaseRaceMindModel

class DriverBase(BaseRaceMindModel):
    code: str = Field(..., max_length=3, description="Three letter driver code")
    first_name: str
    last_name: str
    date_of_birth: Optional[datetime.date] = None
    nationality: Optional[str] = None
    
    source: str = Field(..., description="Data provenance source")
    source_id: Optional[str] = None

class DriverCreate(DriverBase):
    pass

class DriverResponse(DriverBase):
    id: int
    created_at: datetime.datetime
    updated_at: datetime.datetime

class ConstructorBase(BaseRaceMindModel):
    name: str
    nationality: Optional[str] = None
    primary_color: Optional[str] = None
    
    source: str
    source_id: Optional[str] = None

class ConstructorCreate(ConstructorBase):
    pass

class ConstructorResponse(ConstructorBase):
    id: int
    created_at: datetime.datetime

class CircuitBase(BaseRaceMindModel):
    name: str
    location: Optional[str] = None
    country: Optional[str] = None
    length_meters: Optional[int] = None
    
    source: str
    source_id: Optional[str] = None

class CircuitCreate(CircuitBase):
    pass

class CircuitResponse(CircuitBase):
    id: int

class SeasonBase(BaseRaceMindModel):
    year: int
    url: Optional[str] = None
    source: str
    source_id: Optional[str] = None

class SeasonCreate(SeasonBase):
    pass

class SeasonResponse(SeasonBase):
    id: int

class RaceBase(BaseRaceMindModel):
    season_id: int
    circuit_id: int
    round_number: int
    name: str
    date: datetime.date
    source: str
    source_id: Optional[str] = None

class RaceCreate(RaceBase):
    pass

class RaceResponse(RaceBase):
    id: int

class SessionBase(BaseRaceMindModel):
    race_id: int
    name: str
    start_time: Optional[datetime.datetime] = None
    source: str
    source_id: Optional[str] = None

class SessionCreate(SessionBase):
    pass

class SessionResponse(SessionBase):
    id: int

class RaceResultBase(BaseRaceMindModel):
    session_id: int
    driver_id: int
    constructor_id: int
    position: Optional[int] = None
    position_text: Optional[str] = None
    points: float = 0.0
    laps: int = 0
    status: Optional[str] = None
    time_milliseconds: Optional[int] = None
    fastest_lap_rank: Optional[int] = None
    fastest_lap_time: Optional[str] = None
    source: str
    source_id: Optional[str] = None

class RaceResultCreate(RaceResultBase):
    pass

class RaceResultResponse(RaceResultBase):
    id: int
