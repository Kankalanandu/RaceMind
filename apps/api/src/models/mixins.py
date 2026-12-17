import datetime
import enum

from sqlalchemy import Column, DateTime, Enum, String


class DataQualityStatus(enum.Enum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    SUSPECT = "SUSPECT"
    MISSING = "MISSING"

class TimestampMixin:
    """Mixin to add creation and update timestamps."""
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)

class ProvenanceMixin:
    """Mixin to add data provenance fields."""
    source = Column(String, nullable=False, index=True)
    source_id = Column(String, nullable=True, index=True)
    ingested_at = Column(DateTime(timezone=True), default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)
    data_quality_status = Column(Enum(DataQualityStatus), default=DataQualityStatus.UNVERIFIED, nullable=False)
