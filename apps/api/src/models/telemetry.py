from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from src.database import Base
from src.models.mixins import ProvenanceMixin, TimestampMixin


class Lap(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "laps"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)
    entry_id = Column(Integer, ForeignKey("entries.id"), nullable=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True, index=True)
    
    lap_number = Column(Integer, nullable=False)
    lap_duration = Column(Float, nullable=True) # Seconds
    
    sector_1_duration = Column(Float, nullable=True)
    sector_2_duration = Column(Float, nullable=True)
    sector_3_duration = Column(Float, nullable=True)
    
    is_pit_out_lap = Column(Boolean, nullable=True, default=False)

    session = relationship("Session")
    entry = relationship("Entry")
    driver = relationship("Driver")

    __table_args__ = (
        UniqueConstraint('session_id', 'driver_id', 'lap_number', name='uq_lap_session_driver_lapnum'),
    )


class Stint(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "stints"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)
    entry_id = Column(Integer, ForeignKey("entries.id"), nullable=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True, index=True)
    
    stint_number = Column(Integer, nullable=False)
    compound = Column(String, nullable=True) # e.g., SOFT, MEDIUM, HARD
    lap_start = Column(Integer, nullable=False)
    lap_end = Column(Integer, nullable=False)
    tyre_age_at_start = Column(Integer, nullable=True)

    session = relationship("Session")
    entry = relationship("Entry")
    driver = relationship("Driver")

    __table_args__ = (
        UniqueConstraint('session_id', 'driver_id', 'stint_number', name='uq_stint_session_driver_stintnum'),
    )


class PitStop(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "pit_stops"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)
    entry_id = Column(Integer, ForeignKey("entries.id"), nullable=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True, index=True)
    
    lap_number = Column(Integer, nullable=False)
    pit_duration = Column(Float, nullable=True)
    lane_duration = Column(Float, nullable=True)

    session = relationship("Session")
    entry = relationship("Entry")
    driver = relationship("Driver")

    __table_args__ = (
        UniqueConstraint('session_id', 'driver_id', 'lap_number', name='uq_pitstop_session_driver_lapnum'),
    )


class TelemetryRecord(Base, ProvenanceMixin):
    """
    High-frequency telemetry storage.
    We exclude TimestampMixin (created_at/updated_at) to save space per row, 
    relying on the actual telemetry timestamp.
    """
    __tablename__ = "telemetry"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False)
    entry_id = Column(Integer, ForeignKey("entries.id"), nullable=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)
    
    timestamp = Column(DateTime(timezone=True), nullable=False)
    
    # Channels
    speed = Column(Integer, nullable=True)
    throttle = Column(Integer, nullable=True)
    brake = Column(Integer, nullable=True)
    rpm = Column(Integer, nullable=True)
    gear = Column(Integer, nullable=True)
    drs = Column(Integer, nullable=True) # Usually mapped to int or bool, storing as int (0-14 usually in F1 API)

    session = relationship("Session")
    entry = relationship("Entry")
    driver = relationship("Driver")

    __table_args__ = (
        UniqueConstraint('session_id', 'driver_id', 'timestamp', name='uq_telemetry_session_driver_time'),
        Index('idx_telemetry_session_driver_time', 'session_id', 'driver_id', 'timestamp'),
    )


class RaceControlEvent(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "race_control"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)
    
    timestamp = Column(DateTime(timezone=True), nullable=False)
    category = Column(String, nullable=False)  # e.g. Flag, SafetyCar
    message = Column(String, nullable=True)
    lap_number = Column(Integer, nullable=True)

    session = relationship("Session")

    __table_args__ = (
        UniqueConstraint('session_id', 'timestamp', 'category', 'message', name='uq_racecontrol_event'),
    )


class WeatherObservation(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "weather_observations"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)

    timestamp = Column(DateTime(timezone=True), nullable=False)
    air_temperature = Column(Float, nullable=True)
    track_temperature = Column(Float, nullable=True)
    humidity = Column(Float, nullable=True)
    pressure = Column(Float, nullable=True)
    wind_speed = Column(Float, nullable=True)
    wind_direction = Column(Integer, nullable=True)
    rainfall = Column(Boolean, nullable=True, default=False)

    session = relationship("Session")

    __table_args__ = (
        UniqueConstraint('session_id', 'timestamp', name='uq_weather_session_time'),
        Index('idx_weather_session_time', 'session_id', 'timestamp'),
    )


class StrategyEvent(Base, TimestampMixin, ProvenanceMixin):
    __tablename__ = "strategy_events"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)
    entry_id = Column(Integer, ForeignKey("entries.id"), nullable=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True, index=True)

    lap_number = Column(Integer, nullable=True)
    event_type = Column(String, nullable=False)  # PIT_STOP, STINT_START, SAFETY_CAR, UNDERCUT
    description = Column(String, nullable=True)
    loss_seconds = Column(Float, nullable=True)

    session = relationship("Session")
    entry = relationship("Entry")
    driver = relationship("Driver")

    __table_args__ = (
        Index('idx_strategy_event_session_lap', 'session_id', 'lap_number'),
    )

