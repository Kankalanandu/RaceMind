from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.models.core import Championship

router = APIRouter(prefix="/championships", tags=["Championships"])


class ChampionshipResponse(BaseModel):
    id: int
    name: str
    short_name: Optional[str] = None
    category: Optional[str] = None
    configuration: Optional[Dict[str, Any]] = None
    capabilities: Optional[List[str]] = None

    model_config = ConfigDict(from_attributes=True)


@router.get("", response_model=List[ChampionshipResponse])
def get_championships(db: Session = Depends(get_db)):
    """
    Returns a list of all active championships supported by the platform.
    """
    return db.query(Championship).order_by(Championship.id.asc()).all()
