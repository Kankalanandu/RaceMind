from sqlalchemy import JSON, Column, Integer, String

from src.database import Base
from src.models.mixins import TimestampMixin


class DataSource(Base, TimestampMixin):
    """
    Registry of external data providers to track provenance.
    """
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True) # e.g. "ergast", "openf1"
    provider_url = Column(String, nullable=True)
    description = Column(String, nullable=True)
    capabilities = Column(JSON, nullable=True, default=[])
    supported_championships = Column(JSON, nullable=True, default=[])
