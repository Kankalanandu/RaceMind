from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.deps import get_current_active_user, get_db
from src.models.user import User
from src.research.schemas import (
    EntityComparisonRequest,
    EntityComparisonResponse,
    MetricQueryRequest,
    MetricQueryResponse,
    ResearchDimension,
    ResearchGroupBy,
    ResearchMetric,
)
from src.research.service import ResearchService

router = APIRouter(prefix="/research", tags=["Research Platform"])


@router.get("/catalog")
def get_research_catalog(current_user: User = Depends(get_current_active_user)) -> Dict[str, Any]:
    """
    Returns the controlled catalog of supported dimensions, metrics, and grouping options.
    Arbitrary SQL is strictly disabled; queries must conform to this catalog.
    """
    return {
        "dimensions": [
            {"name": d.value, "label": d.name.capitalize()}
            for d in ResearchDimension
        ],
        "metrics": [
            {
                "name": m.value,
                "label": m.value.replace("_", " ").title(),
                "description": f"Aggregated {m.value} across selected dimension",
            }
            for m in ResearchMetric
        ],
        "group_by_options": [
            {"name": g.value, "label": g.name.capitalize()}
            for g in ResearchGroupBy
        ],
        "semantic_invariant": "OBSERVED FACT != PREDICTION != SIMULATION",
        "sql_execution_allowed": False,
    }


@router.post("/query", response_model=MetricQueryResponse)
def execute_research_query(
    request: MetricQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> MetricQueryResponse:
    """
    Executes a controlled, safe metric query against the canonical database.
    Translates whitelisted dimensions and metrics into deterministic SQLAlchemy expressions.
    Never executes raw SQL.
    """
    service = ResearchService(db)
    try:
        return service.execute_metric_query(request)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/compare", response_model=EntityComparisonResponse)
def compare_research_entities(
    request: EntityComparisonRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> EntityComparisonResponse:
    """
    Executes a head-to-head analytical comparison between two motorsport entities
    (e.g., Driver A vs Driver B, Constructor A vs Constructor B).
    """
    service = ResearchService(db)
    try:
        return service.compare_entities(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")


@router.get("/provenance")
def get_research_provenance(current_user: User = Depends(get_current_active_user)) -> Dict[str, Any]:
    """
    Returns dataset provenance, auditability standards, and semantic rules.
    """
    return {
        "data_source": "canonical_authoritative_database",
        "supported_tiers": ["OBSERVED_FACT", "DERIVED_METRIC"],
        "data_quality_status": "VERIFIED",
        "semantic_invariants": [
            "Authoritative race records are read-only and immutable",
            "Derived metrics are calculated strictly database-side via SQLAlchemy expressions",
            "Simulated and predictive values are prohibited from the research database layer",
        ],
    }
