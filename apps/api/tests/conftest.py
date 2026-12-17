import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.deps import get_db
from src.core.rate_limit import auth_rate_limiter
from src.database import Base
from src.main import app


@pytest.fixture(scope="session")
def engine():
    # Import all models to ensure they are registered with Base.metadata
    import os

    from src.models.core import Championship, Circuit, Constructor, Driver, Season  # noqa: F401
    from src.models.event import Race, Session  # noqa: F401
    from src.models.integration import DataSource  # noqa: F401
    from src.models.ml import FeatureSet, MLModel, Prediction  # noqa: F401
    from src.models.result import RaceResult  # noqa: F401
    from src.models.simulation import SimulationResult, SimulationScenario  # noqa: F401
    from src.models.telemetry import (  # noqa: F401
        Lap,
        PitStop,
        RaceControlEvent,
        Stint,
        StrategyEvent,
        TelemetryRecord,
        WeatherObservation,
    )
    from src.models.user import User  # noqa: F401
    test_db_url = os.environ.get("TEST_DATABASE_URL")
    if test_db_url:
        engine = create_engine(test_db_url, pool_pre_ping=True)
    else:
        db_path = "./test_racemind.db"
        if os.path.exists(db_path):
            os.remove(db_path)
        engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    print("TABLES REGISTERED:", Base.metadata.tables.keys())
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db_session(engine):
    auth_rate_limiter.reset()
    connection = engine.connect()
    transaction = connection.begin()
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=connection)
    session = SessionLocal()
    
    from sqlalchemy import event
    nested = connection.begin_nested()
    
    @event.listens_for(session, "after_transaction_end")
    def end_savepoint(session, transaction):
        nonlocal nested
        if not nested.is_active:
            nested = connection.begin_nested()
            
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()

@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
            
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
