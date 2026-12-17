import datetime
import logging
from typing import Any, Dict, Type

from sqlalchemy.orm import Session

from src.models.core import Driver
from src.models.ingestion import IngestionJob, IngestionStatus

from .providers.base import ProviderAdapter
from .providers.demo import DemoAdapter
from .providers.f2 import F2Adapter
from .providers.openf1 import OpenF1Adapter
from .providers.wec import WECAdapter

logger = logging.getLogger(__name__)

PROVIDERS: Dict[str, Type[ProviderAdapter]] = {
    "openf1": OpenF1Adapter,
    "demo": DemoAdapter,
    "f2_stub": F2Adapter,
    "wec_stub": WECAdapter
}

class IngestionPipeline:
    def __init__(self, db: Session, provider_name: str, championship_id: int = None):
        self.db = db
        self.provider_name = provider_name
        self.championship_id = championship_id
        
        adapter_cls = PROVIDERS.get(provider_name)
        if not adapter_cls:
            raise ValueError(f"Unknown provider: {provider_name}")
            
        self.adapter = adapter_cls()

    async def run_driver_ingestion(self) -> IngestionJob:
        """
        Executes the mandatory pipeline:
        Fetch -> Validate -> Normalize -> Store -> Update Job Status
        """
        # 1. Create Job Record (Provenance/Status Tracking)
        job = IngestionJob(
            provider=self.provider_name,
            entity_type="driver",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        logger.info(f"Started driver ingestion job {job.id} for provider {self.provider_name}")
        
        try:
            # 2. Fetch Raw Data via Adapter
            raw_data_list = await self.adapter.fetch_drivers()
            
            processed_count = 0
            for raw_item in raw_data_list:
                # 3. Normalize Data
                normalized_data = self.adapter.normalize_driver(raw_item)
                code = normalized_data.get("code")
                
                # 4. Idempotency & Deduplication Check
                existing_driver = self.db.query(Driver).filter(Driver.code == code).first()
                if existing_driver:
                    # Update existing (if we want to allow updating)
                    existing_driver.first_name = normalized_data["first_name"]
                    existing_driver.last_name = normalized_data["last_name"]
                    existing_driver.nationality = normalized_data["nationality"]
                    existing_driver.source = normalized_data["source"]
                    existing_driver.source_id = normalized_data["source_id"]
                    existing_driver.ingested_at = datetime.datetime.now(datetime.timezone.utc)
                else:
                    # 5. Canonical Store
                    new_driver = Driver(**normalized_data)
                    self.db.add(new_driver)
                
                processed_count += 1
                
            self.db.commit()
            
            # 6. Mark Success
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
            
            logger.info(f"Ingestion job {job.id} completed. Processed {processed_count} drivers.")
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
            
        return job

    async def run_meeting_ingestion(self) -> IngestionJob:
        from src.models.core import Circuit, Season
        from src.models.event import Race
        job = IngestionJob(
            provider=self.provider_name,
            entity_type="meeting",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        try:
            raw_data_list = await self.adapter.fetch_meetings()
            processed_count = 0
            for raw_item in raw_data_list:
                norm = self.adapter.normalize_meeting(raw_item)
                
                # Season
                season_data = norm["season"]
                season = self.db.query(Season).filter(
                    Season.year == season_data["year"],
                    Season.championship_id == self.championship_id
                ).first()
                if not season:
                    season = Season(championship_id=self.championship_id, **season_data)
                    self.db.add(season)
                    self.db.flush()
                
                # Circuit
                circuit_data = norm["circuit"]
                circuit = self.db.query(Circuit).filter(Circuit.name == circuit_data["name"]).first()
                if not circuit:
                    circuit = Circuit(**circuit_data)
                    self.db.add(circuit)
                    self.db.flush()
                
                # Race
                race_data = norm["race"]
                race = self.db.query(Race).filter(Race.season_id == season.id, Race.round_number == race_data["round_number"]).first()
                if not race:
                    race = Race(
                        season_id=season.id,
                        circuit_id=circuit.id,
                        **race_data
                    )
                    self.db.add(race)
                else:
                    race.name = race_data["name"]
                    race.date = race_data["date"]
                
                processed_count += 1
                
            self.db.commit()
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
            
        return job

    async def run_session_ingestion(self) -> IngestionJob:
        from src.models.event import Race
        from src.models.event import Session as RaceSession
        job = IngestionJob(
            provider=self.provider_name,
            entity_type="session",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        try:
            raw_data_list = await self.adapter.fetch_sessions()
            processed_count = 0
            for raw_item in raw_data_list:
                norm = self.adapter.normalize_session(raw_item)
                
                # Find Race by source_id
                race = self.db.query(Race).filter(Race.source_id == norm["race_source_id"], Race.source == self.provider_name).first()
                if not race:
                    continue # Skip session if we don't know the race
                
                session_obj = self.db.query(RaceSession).filter(RaceSession.race_id == race.id, RaceSession.name == norm["name"]).first()
                if not session_obj:
                    session_obj = RaceSession(
                        race_id=race.id,
                        name=norm["name"],
                        start_time=norm["start_time"],
                        source=norm["source"],
                        source_id=norm["source_id"]
                    )
                    self.db.add(session_obj)
                else:
                    session_obj.start_time = norm["start_time"]
                    
                processed_count += 1
                
            self.db.commit()
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
            
        return job

    async def run_result_ingestion(self) -> IngestionJob:
        from src.models.core import Constructor, Driver
        from src.models.event import Session as RaceSession
        from src.models.result import RaceResult
        
        job = IngestionJob(
            provider=self.provider_name,
            entity_type="result",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        try:
            raw_data_list = await self.adapter.fetch_results()
            processed_count = 0
            for raw_item in raw_data_list:
                norm = self.adapter.normalize_result(raw_item)
                
                session = self.db.query(RaceSession).filter(RaceSession.source_id == norm["session_source_id"], RaceSession.source == self.provider_name).first()
                if not session:
                    continue
                    
                driver = self.db.query(Driver).filter(Driver.source_id == norm["driver_source_id"], Driver.source == self.provider_name).first()
                if not driver:
                    continue
                    
                constructor = self.db.query(Constructor).filter(Constructor.name == norm["constructor_name"]).first()
                if not constructor:
                    constructor = Constructor(name=norm["constructor_name"], source=self.provider_name)
                    self.db.add(constructor)
                    self.db.flush()
                    
                result = self.db.query(RaceResult).filter(RaceResult.session_id == session.id, RaceResult.driver_id == driver.id).first()
                if not result:
                    result = RaceResult(
                        session_id=session.id,
                        driver_id=driver.id,
                        constructor_id=constructor.id,
                        position=norm["position"],
                        position_text=norm["position_text"],
                        points=norm["points"],
                        laps=norm["laps"],
                        status=norm["status"],
                        source=norm["source"],
                        source_id=norm["source_id"]
                    )
                    self.db.add(result)
                else:
                    result.position = norm["position"]
                    result.position_text = norm["position_text"]
                    result.points = norm["points"]
                    result.laps = norm["laps"]
                    result.status = norm["status"]
                    
                processed_count += 1
                
            self.db.commit()
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
            
        return job
    async def run_lap_ingestion(self, session_source_id: str) -> IngestionJob:
        from src.models.core import Driver
        from src.models.event import Session as RaceSession
        from src.models.telemetry import Lap
        
        job = IngestionJob(
            provider=self.provider_name,
            entity_type="lap",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        
        try:
            raw_data_list = await self.adapter.fetch_laps(session_source_id)
            processed_count = 0
            session = self.db.query(RaceSession).filter(RaceSession.source_id == session_source_id, RaceSession.source == self.provider_name).first()
            if not session:
                raise ValueError(f"Session {session_source_id} not found in DB")
                
            # Preload drivers to avoid N+1
            drivers = {d.source_id: d for d in self.db.query(Driver).filter(Driver.source == self.provider_name).all()}
            
            for raw_item in raw_data_list:
                norm = self.adapter.normalize_lap(raw_item)
                driver = drivers.get(norm["driver_source_id"])
                if not driver or not norm["lap_number"]:
                    continue
                    
                lap = self.db.query(Lap).filter(Lap.session_id == session.id, Lap.driver_id == driver.id, Lap.lap_number == norm["lap_number"]).first()
                if not lap:
                    lap = Lap(
                        session_id=session.id,
                        driver_id=driver.id,
                        lap_number=norm["lap_number"],
                        lap_duration=norm["lap_duration"],
                        sector_1_duration=norm["sector_1_duration"],
                        sector_2_duration=norm["sector_2_duration"],
                        sector_3_duration=norm["sector_3_duration"],
                        is_pit_out_lap=norm["is_pit_out_lap"],
                        source=norm["source"],
                        source_id=norm["source_id"]
                    )
                    self.db.add(lap)
                else:
                    lap.lap_duration = norm["lap_duration"]
                    lap.sector_1_duration = norm["sector_1_duration"]
                    lap.sector_2_duration = norm["sector_2_duration"]
                    lap.sector_3_duration = norm["sector_3_duration"]
                
                processed_count += 1
                
            self.db.commit()
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        return job

    async def run_stint_ingestion(self, session_source_id: str) -> IngestionJob:
        from src.models.core import Driver
        from src.models.event import Session as RaceSession
        from src.models.telemetry import Stint
        
        job = IngestionJob(
            provider=self.provider_name,
            entity_type="stint",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        try:
            raw_data_list = await self.adapter.fetch_stints(session_source_id)
            processed_count = 0
            session = self.db.query(RaceSession).filter(RaceSession.source_id == session_source_id, RaceSession.source == self.provider_name).first()
            if not session:
                raise ValueError(f"Session {session_source_id} not found in DB")
                
            drivers = {d.source_id: d for d in self.db.query(Driver).filter(Driver.source == self.provider_name).all()}
            for raw_item in raw_data_list:
                norm = self.adapter.normalize_stint(raw_item)
                driver = drivers.get(norm["driver_source_id"])
                if not driver or not norm["stint_number"]:
                    continue
                stint = self.db.query(Stint).filter(Stint.session_id == session.id, Stint.driver_id == driver.id, Stint.stint_number == norm["stint_number"]).first()
                if not stint:
                    stint = Stint(
                        session_id=session.id,
                        driver_id=driver.id,
                        stint_number=norm["stint_number"],
                        compound=norm["compound"],
                        lap_start=norm["lap_start"],
                        lap_end=norm["lap_end"],
                        tyre_age_at_start=norm["tyre_age_at_start"],
                        source=norm["source"],
                        source_id=norm["source_id"]
                    )
                    self.db.add(stint)
                processed_count += 1
            self.db.commit()
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        return job

    async def run_pit_stop_ingestion(self, session_source_id: str) -> IngestionJob:
        from src.models.core import Driver
        from src.models.event import Session as RaceSession
        from src.models.telemetry import PitStop
        job = IngestionJob(
            provider=self.provider_name,
            entity_type="pit_stop",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        try:
            raw_data_list = await self.adapter.fetch_pit_stops(session_source_id)
            processed_count = 0
            session = self.db.query(RaceSession).filter(RaceSession.source_id == session_source_id, RaceSession.source == self.provider_name).first()
            if not session:
                raise ValueError(f"Session {session_source_id} not found in DB")
                
            drivers = {d.source_id: d for d in self.db.query(Driver).filter(Driver.source == self.provider_name).all()}
            for raw_item in raw_data_list:
                norm = self.adapter.normalize_pit_stop(raw_item)
                driver = drivers.get(norm["driver_source_id"])
                if not driver or not norm["lap_number"]:
                    continue
                pit = self.db.query(PitStop).filter(PitStop.session_id == session.id, PitStop.driver_id == driver.id, PitStop.lap_number == norm["lap_number"]).first()
                if not pit:
                    pit = PitStop(
                        session_id=session.id,
                        driver_id=driver.id,
                        lap_number=norm["lap_number"],
                        pit_duration=norm["pit_duration"],
                        lane_duration=norm["lane_duration"],
                        source=norm["source"],
                        source_id=norm["source_id"]
                    )
                    self.db.add(pit)
                processed_count += 1
            self.db.commit()
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        return job

    async def run_telemetry_ingestion(self, session_source_id: str) -> IngestionJob:
        from src.models.core import Driver
        from src.models.event import Session as RaceSession
        from src.models.telemetry import TelemetryRecord
        job = IngestionJob(
            provider=self.provider_name,
            entity_type="telemetry",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        try:
            session = self.db.query(RaceSession).filter(RaceSession.source_id == session_source_id, RaceSession.source == self.provider_name).first()
            if not session:
                raise ValueError(f"Session {session_source_id} not found in DB")
                
            drivers = self.db.query(Driver).filter(Driver.source == self.provider_name).all()
            processed_count = 0
            
            for driver in drivers:
                # Fetch per driver to avoid massive payloads
                raw_data_list = await self.adapter.fetch_telemetry(session_source_id, driver.source_id)
                # To be efficient with telemetry, we'll do bulk inserts instead of querying one by one
                # Note: This is an additive sync. For idempotency on telemetry, we'd normally clear existing records for the session/driver first.
                if raw_data_list:
                    # Clear existing telemetry for this driver in this session to ensure idempotency cleanly
                    self.db.query(TelemetryRecord).filter(TelemetryRecord.session_id == session.id, TelemetryRecord.driver_id == driver.id).delete()
                    self.db.flush()
                    
                    batch = []
                    for raw_item in raw_data_list:
                        norm = self.adapter.normalize_telemetry(raw_item)
                        if not norm["timestamp"]:
                            continue
                        batch.append(TelemetryRecord(
                            session_id=session.id,
                            driver_id=driver.id,
                            timestamp=norm["timestamp"],
                            speed=norm["speed"],
                            throttle=norm["throttle"],
                            brake=norm["brake"],
                            rpm=norm["rpm"],
                            gear=norm["gear"],
                            drs=norm["drs"],
                            source=norm["source"]
                        ))
                        processed_count += 1
                    
                    if batch:
                        self.db.add_all(batch)
                        self.db.commit()
                        
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        return job

    async def run_race_control_ingestion(self, session_source_id: str) -> IngestionJob:
        from src.models.event import Session as RaceSession
        from src.models.telemetry import RaceControlEvent

        job = IngestionJob(
            provider=self.provider_name,
            entity_type="race_control",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        try:
            raw_data_list = await self.adapter.fetch_race_control(session_source_id)
            processed_count = 0
            session = self.db.query(RaceSession).filter(
                RaceSession.source_id == session_source_id,
                RaceSession.source == self.provider_name
            ).first()
            if not session:
                raise ValueError(f"Session {session_source_id} not found in DB")

            for raw_item in raw_data_list:
                norm = self.adapter.normalize_race_control(raw_item)
                if not norm["timestamp"]:
                    continue

                existing = self.db.query(RaceControlEvent).filter(
                    RaceControlEvent.session_id == session.id,
                    RaceControlEvent.timestamp == norm["timestamp"],
                    RaceControlEvent.category == norm["category"],
                    RaceControlEvent.message == norm["message"]
                ).first()
                if not existing:
                    event = RaceControlEvent(
                        session_id=session.id,
                        timestamp=norm["timestamp"],
                        category=norm["category"],
                        message=norm["message"],
                        lap_number=norm["lap_number"],
                        source=norm["source"],
                        source_id=norm["source_id"]
                    )
                    self.db.add(event)
                processed_count += 1

            self.db.commit()
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        return job

    async def run_weather_ingestion(self, session_source_id: str) -> IngestionJob:
        from src.ingestion.validation import DataQualityValidator
        from src.models.event import Session as RaceSession
        from src.models.mixins import DataQualityStatus
        from src.models.telemetry import WeatherObservation

        job = IngestionJob(
            provider=self.provider_name,
            entity_type="weather",
            status=IngestionStatus.RUNNING,
            started_at=datetime.datetime.now(datetime.timezone.utc)
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)

        try:
            raw_data_list = await self.adapter.fetch_weather(session_source_id)
            processed_count = 0
            session = self.db.query(RaceSession).filter(
                RaceSession.source_id == session_source_id,
                RaceSession.source == self.provider_name
            ).first()
            if not session:
                raise ValueError(f"Session {session_source_id} not found in DB")

            for raw_item in raw_data_list:
                norm = self.adapter.normalize_weather(raw_item)
                if not norm.get("timestamp"):
                    continue

                norm = DataQualityValidator.validate_weather(norm)

                existing = self.db.query(WeatherObservation).filter(
                    WeatherObservation.session_id == session.id,
                    WeatherObservation.timestamp == norm["timestamp"]
                ).first()

                if existing:
                    existing.air_temperature = norm.get("air_temperature")
                    existing.track_temperature = norm.get("track_temperature")
                    existing.humidity = norm.get("humidity")
                    existing.pressure = norm.get("pressure")
                    existing.wind_speed = norm.get("wind_speed")
                    existing.wind_direction = norm.get("wind_direction")
                    existing.rainfall = norm.get("rainfall", False)
                    existing.data_quality_status = DataQualityStatus.VERIFIED
                else:
                    obs = WeatherObservation(
                        session_id=session.id,
                        timestamp=norm["timestamp"],
                        air_temperature=norm.get("air_temperature"),
                        track_temperature=norm.get("track_temperature"),
                        humidity=norm.get("humidity"),
                        pressure=norm.get("pressure"),
                        wind_speed=norm.get("wind_speed"),
                        wind_direction=norm.get("wind_direction"),
                        rainfall=norm.get("rainfall", False),
                        source=norm["source"],
                        source_id=norm.get("source_id"),
                        data_quality_status=DataQualityStatus.VERIFIED
                    )
                    self.db.add(obs)
                processed_count += 1

            self.db.commit()
            job.status = IngestionStatus.SUCCESS
            job.records_processed = processed_count
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            logger.error(f"Ingestion job {job.id} failed: {str(e)}")
            job.status = IngestionStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.datetime.now(datetime.timezone.utc)
            self.db.commit()
        return job

    async def run_full_ingestion(self) -> Dict[str, Any]:
        """
        Executes a complete coordinated ingestion pipeline:
        1. Register DataSource registry entry.
        2. Ingest drivers and meetings.
        3. Ingest sessions and results.
        4. Ingest laps, stints, pit stops, telemetry, race control, and weather.
        """
        from src.models.event import Session as RaceSession
        from src.models.integration import DataSource

        # Register data source
        ds = self.db.query(DataSource).filter(DataSource.name == self.provider_name).first()
        if not ds:
            ds = DataSource(
                name=self.provider_name,
                provider_url="https://api.openf1.org/v1" if self.provider_name == "openf1" else "local://sample_data",
                description=f"Automated ingestion adapter for {self.provider_name}",
                capabilities=self.adapter.capabilities,
                supported_championships=self.adapter.supported_championships
            )
            self.db.add(ds)
        else:
            ds.capabilities = self.adapter.capabilities
            ds.supported_championships = self.adapter.supported_championships
            
        self.db.commit()

        results = {}
        # Core data
        results["drivers"] = (await self.run_driver_ingestion()).status.value
        results["meetings"] = (await self.run_meeting_ingestion()).status.value
        results["sessions"] = (await self.run_session_ingestion()).status.value
        results["results"] = (await self.run_result_ingestion()).status.value

        # Session-specific data
        sessions = self.db.query(RaceSession).filter(RaceSession.source == self.provider_name).all()
        laps_count = 0
        stints_count = 0
        pits_count = 0
        weather_count = 0
        rc_count = 0
        telemetry_count = 0

        for sess in sessions:
            if sess.source_id:
                job_lap = await self.run_lap_ingestion(sess.source_id)
                laps_count += job_lap.records_processed or 0

                job_stint = await self.run_stint_ingestion(sess.source_id)
                stints_count += job_stint.records_processed or 0

                job_pit = await self.run_pit_stop_ingestion(sess.source_id)
                pits_count += job_pit.records_processed or 0

                job_weather = await self.run_weather_ingestion(sess.source_id)
                weather_count += job_weather.records_processed or 0

                job_rc = await self.run_race_control_ingestion(sess.source_id)
                rc_count += job_rc.records_processed or 0

                job_telem = await self.run_telemetry_ingestion(sess.source_id)
                telemetry_count += job_telem.records_processed or 0

        results["laps_processed"] = laps_count
        results["stints_processed"] = stints_count
        results["pit_stops_processed"] = pits_count
        results["weather_processed"] = weather_count
        results["race_control_processed"] = rc_count
        results["telemetry_processed"] = telemetry_count
        results["status"] = "COMPLETED"

        return results


