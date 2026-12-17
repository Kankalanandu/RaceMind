from sqlalchemy import Column, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from src.database import Base
from src.models.mixins import ProvenanceMixin, TimestampMixin


class RaceResult(Base, TimestampMixin, ProvenanceMixin):
    """
    Authoritative observed race results. 
    MUST NOT BE USED for simulation or prediction outputs.
    """
    __tablename__ = "race_results"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False)
    entry_id = Column(Integer, ForeignKey("entries.id"), nullable=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)
    constructor_id = Column(Integer, ForeignKey("constructors.id"), nullable=True)
    
    position = Column(Integer, nullable=True) # None if DNF/DNS
    position_text = Column(String, nullable=True) # e.g. "1", "R", "W"
    points = Column(Float, nullable=False, default=0.0)
    laps = Column(Integer, nullable=False, default=0)
    status = Column(String, nullable=True) # e.g. "Finished", "+1 Lap", "Engine"
    
    time_milliseconds = Column(Integer, nullable=True) # Total time if finished
    fastest_lap_rank = Column(Integer, nullable=True)
    fastest_lap_time = Column(String, nullable=True)

    session = relationship("Session")
    driver = relationship("Driver")
    constructor = relationship("Constructor")

    __table_args__ = (
        UniqueConstraint('session_id', 'driver_id', name='uq_result_session_driver'),
    )
