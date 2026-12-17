from sqlalchemy import JSON, Column, Date, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from src.database import Base
from src.models.mixins import ProvenanceMixin, TimestampMixin


class Championship(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "championships"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True, index=True)
    short_name = Column(String, nullable=True)
    category = Column(String, nullable=True)
    configuration = Column(JSON, nullable=True, default={})
    capabilities = Column(JSON, nullable=True, default=[])


class Circuit(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "circuits"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True, index=True)
    location = Column(String, nullable=True)
    country = Column(String, nullable=True)
    length_meters = Column(Integer, nullable=True)


class Constructor(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "constructors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True, index=True)
    nationality = Column(String, nullable=True)
    primary_color = Column(String, nullable=True)


class Driver(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(3), nullable=False, index=True)  # e.g. VER, HAM
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    date_of_birth = Column(Date, nullable=True)
    nationality = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('code', 'first_name', 'last_name', name='uq_driver_code_name'),
    )


class Season(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "seasons"

    id = Column(Integer, primary_key=True, index=True)
    championship_id = Column(Integer, ForeignKey("championships.id"), nullable=True)
    year = Column(Integer, nullable=False, index=True)
    url = Column(String, nullable=True)

    championship = relationship("Championship")

    __table_args__ = (
        UniqueConstraint('championship_id', 'year', name='uq_season_champ_year'),
    )


class Entry(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "entries"

    id = Column(Integer, primary_key=True, index=True)
    championship_id = Column(Integer, ForeignKey("championships.id"), nullable=False)
    season_id = Column(Integer, ForeignKey("seasons.id"), nullable=True)
    constructor_id = Column(Integer, ForeignKey("constructors.id"), nullable=True) # Team/Entrant
    
    entry_number = Column(String, nullable=True)
    vehicle_class = Column(String, nullable=True) # e.g., "Hypercar", "LMP2", "LMGT3"
    
    championship = relationship("Championship")
    season = relationship("Season")
    constructor = relationship("Constructor")


class EntryDriver(Base):
    __tablename__ = "entry_drivers"
    
    id = Column(Integer, primary_key=True, index=True)
    entry_id = Column(Integer, ForeignKey("entries.id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=False)
    
    entry = relationship("Entry")
    driver = relationship("Driver")

