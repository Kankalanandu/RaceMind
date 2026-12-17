import enum

from sqlalchemy import Column, DateTime, Enum, Integer, String

from src.database import Base
from src.models.mixins import TimestampMixin


class IngestionStatus(enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"

class IngestionJob(Base, TimestampMixin):
    __tablename__ = "ingestion_jobs"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String, nullable=False, index=True)
    entity_type = Column(String, nullable=False, index=True)
    status = Column(Enum(IngestionStatus), default=IngestionStatus.PENDING, nullable=False)
    
    records_processed = Column(Integer, default=0)
    error_message = Column(String, nullable=True)
    
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
