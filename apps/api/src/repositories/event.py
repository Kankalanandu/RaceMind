from typing import Optional

from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.models.event import Race
from src.models.event import Session as RaceSession
from src.repositories.base import BaseRepository


class RaceCreate(BaseModel):
    season_id: int
    circuit_id: int
    round_number: int
    name: str
    date: str
    source: str
    source_id: Optional[str] = None

class SessionCreate(BaseModel):
    race_id: int
    name: str
    start_time: Optional[str] = None
    source: str
    source_id: Optional[str] = None

class EmptyUpdate(BaseModel):
    pass

class RaceRepository(BaseRepository[Race, RaceCreate, EmptyUpdate]):
    def get_by_season_and_round(self, db: Session, season_id: int, round_number: int) -> Optional[Race]:
        return db.query(Race).filter(Race.season_id == season_id, Race.round_number == round_number).first()
        
    def get_by_season(self, db: Session, season_id: int, skip: int = 0, limit: int = 100):
        return db.query(Race).filter(Race.season_id == season_id).order_by(Race.round_number).offset(skip).limit(limit).all()

class SessionRepository(BaseRepository[RaceSession, SessionCreate, EmptyUpdate]):
    def get_by_race_and_name(self, db: Session, race_id: int, name: str) -> Optional[RaceSession]:
        return db.query(RaceSession).filter(RaceSession.race_id == race_id, RaceSession.name == name).first()

    def get_by_race(self, db: Session, race_id: int, skip: int = 0, limit: int = 100):
        return db.query(RaceSession).filter(RaceSession.race_id == race_id).offset(skip).limit(limit).all()

race_repo = RaceRepository(Race)
session_repo = SessionRepository(RaceSession)
