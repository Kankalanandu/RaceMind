from racemind_schemas import DriverCreate
from sqlalchemy.orm import Session

from src.core.exceptions import ConflictError, NotFoundError
from src.models.core import Driver
from src.repositories.core import driver_repo


def get_drivers(db: Session, skip: int = 0, limit: int = 100, championship_id: int = None) -> list[Driver]:
    if championship_id:
        from src.models.core import Season
        from src.models.event import Race
        from src.models.event import Session as RaceSession
        from src.models.result import RaceResult
        return (
            db.query(Driver)
            .join(RaceResult)
            .join(RaceSession, RaceResult.session_id == RaceSession.id)
            .join(Race)
            .join(Season)
            .filter(Season.championship_id == championship_id)
            .distinct()
            .offset(skip)
            .limit(limit)
            .all()
        )
    return driver_repo.get_multi(db, skip=skip, limit=limit)

def get_driver(db: Session, driver_id: int) -> Driver:
    driver = driver_repo.get(db, id=driver_id)
    if not driver:
        raise NotFoundError("Driver not found")
    return driver

def create_driver(db: Session, driver_in: DriverCreate) -> Driver:
    existing_driver = driver_repo.get_by_code(db, code=driver_in.code)
    if existing_driver:
        raise ConflictError(f"Driver with code {driver_in.code} already exists")
    
    return driver_repo.create(db, obj_in=driver_in)
