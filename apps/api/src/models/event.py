from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from src.database import Base
from src.models.mixins import ProvenanceMixin, TimestampMixin


class Race(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "races"

    id = Column(Integer, primary_key=True, index=True)
    season_id = Column(Integer, ForeignKey("seasons.id"), nullable=False)
    circuit_id = Column(Integer, ForeignKey("circuits.id"), nullable=False)
    
    round_number = Column(Integer, nullable=False)
    name = Column(String, nullable=False)
    date = Column(Date, nullable=False)

    season = relationship("Season")
    circuit = relationship("Circuit")

    __table_args__ = (
        UniqueConstraint('season_id', 'round_number', name='uq_race_season_round'),
    )

class Session(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    race_id = Column(Integer, ForeignKey("races.id"), nullable=False)
    
    name = Column(String, nullable=False) # e.g., "FP1", "Qualifying", "Race"
    start_time = Column(DateTime(timezone=True), nullable=True)

    race = relationship("Race")

    __table_args__ = (
        UniqueConstraint('race_id', 'name', name='uq_session_race_name'),
    )
