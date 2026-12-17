from typing import Any, List

from fastapi import APIRouter, Depends, Query
from racemind_schemas import DriverCreate, DriverResponse
from sqlalchemy.orm import Session

from src.api import deps
from src.models.user import User
from src.services import driver_service

router = APIRouter()

@router.get("/", response_model=List[DriverResponse])
def read_drivers(
    championship_id: int = Query(None),
    db: Session = Depends(deps.get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
) -> Any:
    """Retrieve drivers with pagination."""
    return driver_service.get_drivers(db, skip=skip, limit=limit, championship_id=championship_id)

@router.post("/", response_model=DriverResponse)
def create_driver(
    driver_in: DriverCreate,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """Create new driver. Requires authentication."""
    return driver_service.create_driver(db, driver_in=driver_in)

@router.get("/{driver_id}", response_model=DriverResponse)
def read_driver(
    driver_id: int,
    db: Session = Depends(deps.get_db),
) -> Any:
    """Get a specific driver by ID."""
    return driver_service.get_driver(db, driver_id=driver_id)
