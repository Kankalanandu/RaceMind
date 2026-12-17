import time
from typing import Any, Dict, List

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from src.models.core import Circuit, Constructor, Driver, Season
from src.models.event import Race
from src.models.event import Session as RaceSession
from src.models.result import RaceResult
from src.models.telemetry import Lap, PitStop
from src.research.schemas import (
    EntityComparisonRequest,
    EntityComparisonResponse,
    EntityMetricCard,
    MetricQueryRequest,
    MetricQueryResponse,
    MetricQueryResultItem,
    QueryProvenance,
    ResearchDimension,
    ResearchGroupBy,
    ResearchMetric,
)


class ResearchService:
    def __init__(self, db: Session):
        self.db = db

    def execute_metric_query(self, req: MetricQueryRequest) -> MetricQueryResponse:
        start_time = time.perf_counter()

        filters_applied: Dict[str, Any] = {}
        if req.filter_season_id:
            filters_applied["season_id"] = req.filter_season_id
        if req.filter_race_id:
            filters_applied["race_id"] = req.filter_race_id
        if req.filter_circuit_id:
            filters_applied["circuit_id"] = req.filter_circuit_id
        if req.filter_driver_id:
            filters_applied["driver_id"] = req.filter_driver_id
        if req.filter_constructor_id:
            filters_applied["constructor_id"] = req.filter_constructor_id

        results: List[MetricQueryResultItem] = []
        records_aggregated = 0

        # 1. Driver Dimension
        if req.dimension == ResearchDimension.DRIVER:
            results, records_aggregated = self._query_driver_metrics(req)

        # 2. Constructor Dimension
        elif req.dimension == ResearchDimension.CONSTRUCTOR:
            results, records_aggregated = self._query_constructor_metrics(req)

        # 3. Circuit Dimension
        elif req.dimension == ResearchDimension.CIRCUIT:
            results, records_aggregated = self._query_circuit_metrics(req)

        # 4. Season Dimension
        elif req.dimension == ResearchDimension.SEASON:
            results, records_aggregated = self._query_season_metrics(req)

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        provenance = QueryProvenance(
            metric=req.metric.value,
            dimension=req.dimension.value,
            group_by=req.group_by.value if req.group_by else "none",
            filters_applied=filters_applied,
            records_aggregated=records_aggregated,
            execution_time_ms=duration_ms,
        )

        return MetricQueryResponse(provenance=provenance, results=results)

    def _query_driver_metrics(self, req: MetricQueryRequest):
        results: List[MetricQueryResultItem] = []
        records_aggregated = 0

        # Race progression group by
        if req.group_by == ResearchGroupBy.RACE and req.filter_driver_id:
            query = (
                self.db.query(
                    Race.id,
                    Race.round_number,
                    Race.name,
                    RaceResult.points,
                    RaceResult.position,
                    RaceResult.laps,
                )
                .select_from(RaceResult)
                .join(RaceSession, RaceResult.session_id == RaceSession.id)
                .join(Race, RaceSession.race_id == Race.id)
                .filter(RaceResult.driver_id == req.filter_driver_id)
            )
            if req.filter_season_id:
                query = query.filter(Race.season_id == req.filter_season_id)
            rows = query.order_by(Race.round_number.asc()).all()
            records_aggregated = len(rows)

            for r_id, r_round, r_name, points, pos, laps in rows:
                val = None
                formatted = "Not Available"
                if req.metric == ResearchMetric.POINTS:
                    val = float(points or 0)
                    formatted = f"{val:.0f} pts"
                elif req.metric == ResearchMetric.AVG_FINISH:
                    val = float(pos) if pos is not None else None
                    formatted = f"P{pos}" if pos else "DNF"
                elif req.metric == ResearchMetric.TOTAL_LAPS:
                    val = float(laps or 0)
                    formatted = f"{int(val)} laps"

                results.append(
                    MetricQueryResultItem(
                        label=f"Round {r_round}: {r_name}",
                        entity_id=r_id,
                        value=val,
                        formatted_value=formatted,
                        sample_size=1,
                    )
                )
            return results, records_aggregated

        # Aggregation across drivers
        if req.metric == ResearchMetric.AVG_LAP_TIME:
            lap_q = (
                self.db.query(
                    Driver.id,
                    Driver.code,
                    Driver.first_name,
                    Driver.last_name,
                    func.avg(Lap.lap_duration).label("avg_lap"),
                    func.count(Lap.id).label("lap_count"),
                )
                .select_from(Lap)
                .join(Driver, Lap.driver_id == Driver.id)
                .filter(Lap.lap_duration.isnot(None), Lap.lap_duration > 0)
            )
            if req.filter_driver_id:
                lap_q = lap_q.filter(Driver.id == req.filter_driver_id)
            lap_rows = lap_q.group_by(Driver.id).order_by(func.avg(Lap.lap_duration).asc()).all()
            records_aggregated = sum(row.lap_count for row in lap_rows)

            for d_id, code, fn, ln, avg_lap, count in lap_rows:
                v = round(float(avg_lap), 3) if avg_lap else None
                if v:
                    mins = int(v // 60)
                    secs = v % 60
                    formatted = f"{mins}:{secs:06.3f}" if mins > 0 else f"{secs:.3f}s"
                else:
                    formatted = "Not Available"
                results.append(
                    MetricQueryResultItem(
                        label=f"{fn} {ln}",
                        secondary_label=code,
                        entity_id=d_id,
                        value=v,
                        formatted_value=formatted,
                        sample_size=count,
                    )
                )
            return results, records_aggregated

        # Standard result aggregation
        q = (
            self.db.query(
                Driver.id,
                Driver.code,
                Driver.first_name,
                Driver.last_name,
                func.sum(RaceResult.points).label("total_points"),
                func.avg(RaceResult.position).label("avg_pos"),
                func.count(RaceResult.id).label("total_races"),
                func.sum(case((RaceResult.position == 1, 1), else_=0)).label("wins"),
                func.sum(case((RaceResult.position <= 3, 1), else_=0)).label("podiums"),
                func.sum(case((RaceResult.position.is_(None), 1), else_=0)).label("dnfs"),
                func.sum(RaceResult.laps).label("total_laps"),
            )
            .select_from(RaceResult)
            .join(Driver, RaceResult.driver_id == Driver.id)
            .join(RaceSession, RaceResult.session_id == RaceSession.id)
            .join(Race, RaceSession.race_id == Race.id)
        )
        if req.filter_season_id:
            q = q.filter(Race.season_id == req.filter_season_id)
        if req.filter_race_id:
            q = q.filter(Race.id == req.filter_race_id)
        if req.filter_driver_id:
            q = q.filter(Driver.id == req.filter_driver_id)

        rows = q.group_by(Driver.id).all()
        records_aggregated = sum(r.total_races for r in rows)

        for d_id, code, fn, ln, pts, avg_pos, total_races, wins, podiums, dnfs, laps in rows:
            val = None
            formatted = "Not Available"

            if req.metric == ResearchMetric.POINTS:
                val = float(pts or 0)
                formatted = f"{val:.0f} pts"
            elif req.metric == ResearchMetric.AVG_FINISH:
                val = round(float(avg_pos), 2) if avg_pos else None
                formatted = f"P{val:.2f}" if val else "Not Available"
            elif req.metric == ResearchMetric.WIN_RATE:
                val = round((float(wins or 0) / total_races * 100), 1) if total_races > 0 else 0.0
                formatted = f"{val:.1f}% ({wins} wins)"
            elif req.metric == ResearchMetric.PODIUM_RATE:
                val = round((float(podiums or 0) / total_races * 100), 1) if total_races > 0 else 0.0
                formatted = f"{val:.1f}% ({podiums} podiums)"
            elif req.metric == ResearchMetric.DNF_COUNT:
                val = float(dnfs or 0)
                formatted = f"{int(val)} DNFs"
            elif req.metric == ResearchMetric.TOTAL_LAPS:
                val = float(laps or 0)
                formatted = f"{int(val)} laps"

            results.append(
                MetricQueryResultItem(
                    label=f"{fn} {ln}",
                    secondary_label=code,
                    entity_id=d_id,
                    value=val,
                    formatted_value=formatted,
                    sample_size=total_races,
                )
            )

        # Sort results logically
        if req.metric in [ResearchMetric.AVG_FINISH]:
            results.sort(key=lambda x: x.value if x.value is not None else 999.0)
        else:
            results.sort(key=lambda x: x.value if x.value is not None else -999.0, reverse=True)

        return results, records_aggregated

    def _query_constructor_metrics(self, req: MetricQueryRequest):
        results: List[MetricQueryResultItem] = []
        q = (
            self.db.query(
                Constructor.id,
                Constructor.name,
                func.sum(RaceResult.points).label("total_points"),
                func.avg(RaceResult.position).label("avg_pos"),
                func.count(RaceResult.id).label("total_entries"),
                func.sum(case((RaceResult.position == 1, 1), else_=0)).label("wins"),
                func.sum(case((RaceResult.position <= 3, 1), else_=0)).label("podiums"),
                func.sum(case((RaceResult.position.is_(None), 1), else_=0)).label("dnfs"),
            )
            .select_from(RaceResult)
            .join(Constructor, RaceResult.constructor_id == Constructor.id)
            .join(RaceSession, RaceResult.session_id == RaceSession.id)
            .join(Race, RaceSession.race_id == Race.id)
        )
        if req.filter_season_id:
            q = q.filter(Race.season_id == req.filter_season_id)
        if req.filter_race_id:
            q = q.filter(Race.id == req.filter_race_id)

        rows = q.group_by(Constructor.id).all()
        records_aggregated = sum(r.total_entries for r in rows)

        for c_id, name, pts, avg_pos, total_entries, wins, podiums, dnfs in rows:
            val = None
            formatted = "Not Available"

            if req.metric == ResearchMetric.POINTS:
                val = float(pts or 0)
                formatted = f"{val:.0f} pts"
            elif req.metric == ResearchMetric.AVG_FINISH:
                val = round(float(avg_pos), 2) if avg_pos else None
                formatted = f"P{val:.2f}" if val else "Not Available"
            elif req.metric == ResearchMetric.WIN_RATE:
                val = round((float(wins or 0) / total_entries * 100), 1) if total_entries > 0 else 0.0
                formatted = f"{val:.1f}% ({wins} wins)"
            elif req.metric == ResearchMetric.PODIUM_RATE:
                val = round((float(podiums or 0) / total_entries * 100), 1) if total_entries > 0 else 0.0
                formatted = f"{val:.1f}% ({podiums} podiums)"
            elif req.metric == ResearchMetric.DNF_COUNT:
                val = float(dnfs or 0)
                formatted = f"{int(val)} DNFs"

            results.append(
                MetricQueryResultItem(
                    label=name,
                    entity_id=c_id,
                    value=val,
                    formatted_value=formatted,
                    sample_size=total_entries,
                )
            )

        if req.metric == ResearchMetric.AVG_FINISH:
            results.sort(key=lambda x: x.value if x.value is not None else 999.0)
        else:
            results.sort(key=lambda x: x.value if x.value is not None else -999.0, reverse=True)

        return results, records_aggregated

    def _query_circuit_metrics(self, req: MetricQueryRequest):
        results: List[MetricQueryResultItem] = []
        circuits = self.db.query(Circuit).all()
        records_aggregated = 0

        for c in circuits:
            races = self.db.query(Race).filter(Race.circuit_id == c.id).all()
            race_ids = [r.id for r in races]
            if not race_ids:
                continue

            if req.metric == ResearchMetric.AVG_LAP_TIME:
                avg_lap = (
                    self.db.query(func.avg(Lap.lap_duration))
                    .join(RaceSession, Lap.session_id == RaceSession.id)
                    .filter(RaceSession.race_id.in_(race_ids), Lap.lap_duration > 0)
                    .scalar()
                )
                val = round(float(avg_lap), 3) if avg_lap else None
                formatted = f"{val:.3f}s" if val else "Not Available"
            elif req.metric == ResearchMetric.AVG_PIT_DURATION:
                avg_pit = (
                    self.db.query(func.avg(PitStop.pit_duration))
                    .join(RaceSession, PitStop.session_id == RaceSession.id)
                    .filter(RaceSession.race_id.in_(race_ids))
                    .scalar()
                )
                val = round(float(avg_pit), 2) if avg_pit else None
                formatted = f"{val:.2f}s" if val else "Not Available"
            else:
                val = float(c.length_meters or 0)
                formatted = f"{c.length_meters}m" if c.length_meters else "Not Available"

            results.append(
                MetricQueryResultItem(
                    label=c.name,
                    secondary_label=c.country,
                    entity_id=c.id,
                    value=val,
                    formatted_value=formatted,
                    sample_size=len(race_ids),
                )
            )
            records_aggregated += len(race_ids)

        return results, records_aggregated

    def _query_season_metrics(self, req: MetricQueryRequest):
        results: List[MetricQueryResultItem] = []
        seasons = self.db.query(Season).order_by(Season.year.desc()).all()
        for s in seasons:
            race_count = self.db.query(Race).filter(Race.season_id == s.id).count()
            results.append(
                MetricQueryResultItem(
                    label=f"{s.year} FIA Formula One World Championship",
                    entity_id=s.id,
                    value=float(race_count),
                    formatted_value=f"{race_count} Grand Prix",
                    sample_size=race_count,
                )
            )
        return results, len(seasons)

    def compare_entities(self, req: EntityComparisonRequest) -> EntityComparisonResponse:
        metrics: List[EntityMetricCard] = []

        if req.entity_type == ResearchDimension.DRIVER:
            d1 = self.db.query(Driver).filter(Driver.id == req.entity_id_1).first()
            d2 = self.db.query(Driver).filter(Driver.id == req.entity_id_2).first()
            if not d1 or not d2:
                raise ValueError("Both drivers must exist to execute comparison")

            entity_1 = {"id": d1.id, "name": f"{d1.first_name} {d1.last_name}", "code": d1.code, "nationality": d1.nationality}
            entity_2 = {"id": d2.id, "name": f"{d2.first_name} {d2.last_name}", "code": d2.code, "nationality": d2.nationality}

            def get_driver_stats(driver_id: int):
                row = (
                    self.db.query(
                        func.sum(RaceResult.points).label("pts"),
                        func.avg(RaceResult.position).label("avg_pos"),
                        func.sum(case((RaceResult.position == 1, 1), else_=0)).label("wins"),
                        func.sum(case((RaceResult.position <= 3, 1), else_=0)).label("podiums"),
                        func.sum(case((RaceResult.position.is_(None), 1), else_=0)).label("dnfs"),
                        func.count(RaceResult.id).label("races"),
                    )
                    .filter(RaceResult.driver_id == driver_id)
                    .first()
                )
                avg_lap = (
                    self.db.query(func.avg(Lap.lap_duration))
                    .filter(Lap.driver_id == driver_id, Lap.lap_duration > 0)
                    .scalar()
                )
                return {
                    "points": float(row.pts or 0) if row else 0.0,
                    "avg_finish": round(float(row.avg_pos), 2) if row and row.avg_pos else None,
                    "wins": int(row.wins or 0) if row else 0,
                    "podiums": int(row.podiums or 0) if row else 0,
                    "dnfs": int(row.dnfs or 0) if row else 0,
                    "races": int(row.races or 0) if row else 0,
                    "avg_lap": round(float(avg_lap), 3) if avg_lap else None,
                }

            s1 = get_driver_stats(d1.id)
            s2 = get_driver_stats(d2.id)

            # 1. Total Points (higher is better)
            winner_pts = 1 if s1["points"] > s2["points"] else (2 if s2["points"] > s1["points"] else None)
            metrics.append(EntityMetricCard(
                metric_name="points",
                display_name="Championship Points",
                value_1=s1["points"],
                formatted_1=f"{s1['points']:.0f} pts",
                value_2=s2["points"],
                formatted_2=f"{s2['points']:.0f} pts",
                winning_entity=winner_pts,
            ))

            # 2. Average Finish (lower is better)
            winner_fin = None
            if s1["avg_finish"] is not None and s2["avg_finish"] is not None:
                winner_fin = 1 if s1["avg_finish"] < s2["avg_finish"] else (2 if s2["avg_finish"] < s1["avg_finish"] else None)
            metrics.append(EntityMetricCard(
                metric_name="avg_finish",
                display_name="Average Finish Position",
                value_1=s1["avg_finish"],
                formatted_1=f"P{s1['avg_finish']:.2f}" if s1["avg_finish"] else "Not Available",
                value_2=s2["avg_finish"],
                formatted_2=f"P{s2['avg_finish']:.2f}" if s2["avg_finish"] else "Not Available",
                winning_entity=winner_fin,
            ))

            # 3. Race Wins (higher is better)
            winner_wins = 1 if s1["wins"] > s2["wins"] else (2 if s2["wins"] > s1["wins"] else None)
            metrics.append(EntityMetricCard(
                metric_name="wins",
                display_name="Grand Prix Victories",
                value_1=float(s1["wins"]),
                formatted_1=f"{s1['wins']} wins",
                value_2=float(s2["wins"]),
                formatted_2=f"{s2['wins']} wins",
                winning_entity=winner_wins,
            ))

            # 4. Podiums (higher is better)
            winner_pods = 1 if s1["podiums"] > s2["podiums"] else (2 if s2["podiums"] > s1["podiums"] else None)
            metrics.append(EntityMetricCard(
                metric_name="podiums",
                display_name="Podium Finishes",
                value_1=float(s1["podiums"]),
                formatted_1=f"{s1['podiums']} podiums",
                value_2=float(s2["podiums"]),
                formatted_2=f"{s2['podiums']} podiums",
                winning_entity=winner_pods,
            ))

            # 5. Average Race Pace (lower is better)
            winner_lap = None
            if s1["avg_lap"] is not None and s2["avg_lap"] is not None:
                winner_lap = 1 if s1["avg_lap"] < s2["avg_lap"] else (2 if s2["avg_lap"] < s1["avg_lap"] else None)
            metrics.append(EntityMetricCard(
                metric_name="avg_lap",
                display_name="Average Race Lap Duration",
                value_1=s1["avg_lap"],
                formatted_1=f"{s1['avg_lap']:.3f}s" if s1["avg_lap"] else "Not Available",
                value_2=s2["avg_lap"],
                formatted_2=f"{s2['avg_lap']:.3f}s" if s2["avg_lap"] else "Not Available",
                winning_entity=winner_lap,
            ))

            # 6. DNF Count (lower is better)
            winner_dnf = 1 if s1["dnfs"] < s2["dnfs"] else (2 if s2["dnfs"] < s1["dnfs"] else None)
            metrics.append(EntityMetricCard(
                metric_name="dnfs",
                display_name="Non-Classifications (DNFs)",
                value_1=float(s1["dnfs"]),
                formatted_1=f"{s1['dnfs']} DNFs",
                value_2=float(s2["dnfs"]),
                formatted_2=f"{s2['dnfs']} DNFs",
                winning_entity=winner_dnf,
            ))

        elif req.entity_type == ResearchDimension.CONSTRUCTOR:
            c1 = self.db.query(Constructor).filter(Constructor.id == req.entity_id_1).first()
            c2 = self.db.query(Constructor).filter(Constructor.id == req.entity_id_2).first()
            if not c1 or not c2:
                raise ValueError("Both constructors must exist to execute comparison")

            entity_1 = {"id": c1.id, "name": c1.name, "nationality": c1.nationality}
            entity_2 = {"id": c2.id, "name": c2.name, "nationality": c2.nationality}

            def get_constructor_stats(cons_id: int):
                row = (
                    self.db.query(
                        func.sum(RaceResult.points).label("pts"),
                        func.avg(RaceResult.position).label("avg_pos"),
                        func.sum(case((RaceResult.position == 1, 1), else_=0)).label("wins"),
                        func.sum(case((RaceResult.position <= 3, 1), else_=0)).label("podiums"),
                        func.sum(case((RaceResult.position.is_(None), 1), else_=0)).label("dnfs"),
                    )
                    .filter(RaceResult.constructor_id == cons_id)
                    .first()
                )
                return {
                    "points": float(row.pts or 0) if row else 0.0,
                    "avg_finish": round(float(row.avg_pos), 2) if row and row.avg_pos else None,
                    "wins": int(row.wins or 0) if row else 0,
                    "podiums": int(row.podiums or 0) if row else 0,
                    "dnfs": int(row.dnfs or 0) if row else 0,
                }

            s1 = get_constructor_stats(c1.id)
            s2 = get_constructor_stats(c2.id)

            winner_pts = 1 if s1["points"] > s2["points"] else (2 if s2["points"] > s1["points"] else None)
            metrics.append(EntityMetricCard(
                metric_name="points",
                display_name="Constructors Championship Points",
                value_1=s1["points"],
                formatted_1=f"{s1['points']:.0f} pts",
                value_2=s2["points"],
                formatted_2=f"{s2['points']:.0f} pts",
                winning_entity=winner_pts,
            ))

            winner_fin = None
            if s1["avg_finish"] is not None and s2["avg_finish"] is not None:
                winner_fin = 1 if s1["avg_finish"] < s2["avg_finish"] else (2 if s2["avg_finish"] < s1["avg_finish"] else None)
            metrics.append(EntityMetricCard(
                metric_name="avg_finish",
                display_name="Average Finishing Position",
                value_1=s1["avg_finish"],
                formatted_1=f"P{s1['avg_finish']:.2f}" if s1["avg_finish"] else "Not Available",
                value_2=s2["avg_finish"],
                formatted_2=f"P{s2['avg_finish']:.2f}" if s2["avg_finish"] else "Not Available",
                winning_entity=winner_fin,
            ))

            winner_wins = 1 if s1["wins"] > s2["wins"] else (2 if s2["wins"] > s1["wins"] else None)
            metrics.append(EntityMetricCard(
                metric_name="wins",
                display_name="Race Wins",
                value_1=float(s1["wins"]),
                formatted_1=f"{s1['wins']} wins",
                value_2=float(s2["wins"]),
                formatted_2=f"{s2['wins']} wins",
                winning_entity=winner_wins,
            ))
        else:
            raise ValueError(f"Entity comparison for {req.entity_type} is not supported.")

        return EntityComparisonResponse(
            entity_type=req.entity_type.value,
            entity_1=entity_1,
            entity_2=entity_2,
            metrics=metrics,
            provenance={
                "data_source": "canonical_authoritative_database",
                "data_quality_status": "VERIFIED",
                "semantic_invariant": "OBSERVED FACT != PREDICTION != SIMULATION",
            },
        )
