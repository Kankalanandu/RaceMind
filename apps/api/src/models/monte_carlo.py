from sqlalchemy import JSON, Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from src.database import Base
from src.models.mixins import ProvenanceMixin, TimestampMixin


class MonteCarloScenario(Base, TimestampMixin, ProvenanceMixin):
    """
    Probabilistic multi-car Monte Carlo scenario for simulating full grid outcomes.
    """
    __tablename__ = "monte_carlo_scenarios"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(String, nullable=True)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False, index=True)

    # Grid definition: e.g. [{"driver_id": 1, "base_strategy": [...], "starting_position": 1, "base_clean_air_pace": 90.0}, ...]
    grid_definition = Column(JSON, nullable=False)

    # Base parameters for all cars (pit losses, fuel burn)
    base_parameters = Column(JSON, nullable=True)

    # Stochastic parameters (standard deviations for lap pace, degradation, pit stops)
    # e.g., {"lap_time_std": 0.3, "deg_std_multiplier": 1.1, "pit_loss_std": 0.8}
    stochastic_parameters = Column(JSON, nullable=True)
    
    num_simulations = Column(Integer, nullable=False, default=100)
    seed = Column(Integer, nullable=True)

    session = relationship("Session")
    jobs = relationship("MonteCarloJob", back_populates="scenario", cascade="all, delete-orphan")


class MonteCarloJob(Base, TimestampMixin, ProvenanceMixin):
    """
    Tracks the execution status and statistical results of a Monte Carlo Scenario.
    """
    __tablename__ = "monte_carlo_jobs"

    id = Column(Integer, primary_key=True, index=True)
    scenario_id = Column(Integer, ForeignKey("monte_carlo_scenarios.id"), nullable=False, index=True)
    
    status = Column(String, nullable=False, default="QUEUED")  # QUEUED, RUNNING, COMPLETED, FAILED
    progress_percent = Column(Float, nullable=False, default=0.0)
    error_message = Column(String, nullable=True)

    # Aggregate results for each driver:
    # {
    #   "1": {
    #     "mean_position": 1.5,
    #     "position_distribution": {"1": 60, "2": 30, "3": 10},
    #     "mean_total_time": 5400.2
    #   }
    # }
    statistical_results = Column(JSON, nullable=True)

    scenario = relationship("MonteCarloScenario", back_populates="jobs")
