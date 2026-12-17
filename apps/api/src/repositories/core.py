from typing import Optional

from pydantic import BaseModel
from racemind_schemas import (
    CircuitCreate,
    ConstructorCreate,
    DriverCreate,
    SeasonCreate,
    UserCreate,
)
from sqlalchemy.orm import Session

from src.models.core import Circuit, Constructor, Driver, Season
from src.models.user import User
from src.repositories.base import BaseRepository


class EmptyUpdate(BaseModel):
    pass

class UserRepository(BaseRepository[User, UserCreate, EmptyUpdate]):
    def get_by_email(self, db: Session, *, email: str) -> Optional[User]:
        return db.query(User).filter(User.email == email).first()

class DriverRepository(BaseRepository[Driver, DriverCreate, EmptyUpdate]):
    def get_by_code(self, db: Session, *, code: str) -> Optional[Driver]:
        return db.query(Driver).filter(Driver.code == code).first()

class ConstructorRepository(BaseRepository[Constructor, ConstructorCreate, EmptyUpdate]):
    pass

class CircuitRepository(BaseRepository[Circuit, CircuitCreate, EmptyUpdate]):
    pass

class SeasonRepository(BaseRepository[Season, SeasonCreate, EmptyUpdate]):
    pass

user_repo = UserRepository(User)
driver_repo = DriverRepository(Driver)
constructor_repo = ConstructorRepository(Constructor)
circuit_repo = CircuitRepository(Circuit)
season_repo = SeasonRepository(Season)
