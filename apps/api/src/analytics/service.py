from sqlalchemy import case, func
from sqlalchemy.orm import Session

from src.analytics.schemas import AnalyticsMetric, ConstructorSeasonPerformance, DataStatus, DriverSeasonPerformance, MetricScope
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.result import RaceResult


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def calculate_driver_season_performance(self, season_id: int, driver_id: int) -> DriverSeasonPerformance:
        scope = MetricScope(season_id=season_id, driver_id=driver_id)
        
        # Use database-side aggregation
        # non_classified heuristic for now: status not in Finished/+1 Lap
        # Real classification should distinguish DNS, DSQ, etc.
        stats = self.db.query(
            func.sum(RaceResult.points).label("total_points"),
            func.avg(RaceResult.position).label("average_finish"),
            func.count(RaceResult.id).label("total_races"),
            func.sum(case(
                # Documented Semantics: If position is null, they did not classify.
                (RaceResult.position.is_(None), 1),
                else_=0
            )).label("non_classified_count")
        ).select_from(RaceResult).join(RaceSession).join(Race).filter(
            Race.season_id == season_id,
            RaceResult.driver_id == driver_id
        ).one()

        if stats.total_races == 0:
            return DriverSeasonPerformance(
                driver_id=driver_id,
                season_id=season_id,
                total_points=AnalyticsMetric(metric="total_points", value=0, unit="points", scope=scope, data_status=DataStatus.UNAVAILABLE),
                average_finish=AnalyticsMetric(metric="average_finish", value=None, unit="position", scope=scope, data_status=DataStatus.UNAVAILABLE),
                dnf_count=AnalyticsMetric(metric="non_classified_count", value=0, unit="count", scope=scope, data_status=DataStatus.UNAVAILABLE)
            )

        avg_finish_val = round(stats.average_finish, 2) if stats.average_finish is not None else None
        
        return DriverSeasonPerformance(
            driver_id=driver_id,
            season_id=season_id,
            total_points=AnalyticsMetric(
                metric="total_points", 
                value=float(stats.total_points or 0.0), 
                unit="points", 
                scope=scope, 
                data_status=DataStatus.AVAILABLE
            ),
            average_finish=AnalyticsMetric(
                metric="average_finish", 
                value=avg_finish_val, 
                unit="position", 
                scope=scope, 
                data_status=DataStatus.AVAILABLE if avg_finish_val is not None else DataStatus.INSUFFICIENT_DATA
            ),
            dnf_count=AnalyticsMetric(
                metric="non_classified_count", 
                value=int(stats.non_classified_count or 0), 
                unit="count", 
                scope=scope, 
                data_status=DataStatus.AVAILABLE
            )
        )

    def calculate_constructor_season_performance(self, season_id: int, constructor_id: int) -> ConstructorSeasonPerformance:
        scope = MetricScope(season_id=season_id, constructor_id=constructor_id)
        
        stats = self.db.query(
            func.sum(RaceResult.points).label("total_points"),
            func.avg(RaceResult.position).label("average_finish"),
            func.count(RaceResult.id).label("total_races")
        ).select_from(RaceResult).join(RaceSession).join(Race).filter(
            Race.season_id == season_id,
            RaceResult.constructor_id == constructor_id
        ).one()

        if stats.total_races == 0:
            return ConstructorSeasonPerformance(
                constructor_id=constructor_id,
                season_id=season_id,
                total_points=AnalyticsMetric(metric="total_points", value=0, unit="points", scope=scope, data_status=DataStatus.UNAVAILABLE),
                average_finish=AnalyticsMetric(metric="average_finish", value=None, unit="position", scope=scope, data_status=DataStatus.UNAVAILABLE)
            )

        avg_finish_val = round(stats.average_finish, 2) if stats.average_finish is not None else None
        
        return ConstructorSeasonPerformance(
            constructor_id=constructor_id,
            season_id=season_id,
            total_points=AnalyticsMetric(
                metric="total_points", 
                value=float(stats.total_points or 0.0), 
                unit="points", 
                scope=scope, 
                data_status=DataStatus.AVAILABLE
            ),
            average_finish=AnalyticsMetric(
                metric="average_finish", 
                value=avg_finish_val, 
                unit="position", 
                scope=scope, 
                data_status=DataStatus.AVAILABLE if avg_finish_val is not None else DataStatus.INSUFFICIENT_DATA
            )
        )
