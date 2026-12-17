import logging
import time

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from racemind_config import settings
from racemind_schemas import HealthResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.api.deps import get_current_superuser, get_db
from src.api.v1.api import api_router
from src.core.middleware import RequestIDMiddleware
from src.database import engine
from src.live.connection_manager import connection_manager
from src.live.ws_endpoint import router as ws_router
from src.models.user import User

# Configure structured timestamped logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("racemind.api")

_is_restricted_env = settings.ENVIRONMENT in {"staging", "production"} and not settings.DEBUG

app = FastAPI(
    title="RaceMind API",
    version="0.1.0",
    description="Backend API for RaceMind Motorsport Analytics & Intelligence Engine",
    docs_url=None if _is_restricted_env else "/docs",
    redoc_url=None if _is_restricted_env else "/redoc",
    openapi_url=None if _is_restricted_env else "/openapi.json",
)

# 0. Trusted Host Protection (enabled when restricted hosts are configured)
if settings.TRUSTED_HOSTS and settings.TRUSTED_HOSTS != ["*"]:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.TRUSTED_HOSTS)

# 1. CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

# 2. Request ID Middleware
app.add_middleware(RequestIDMiddleware)


# 3. HTTP Security Headers Middleware
@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# Runtime metrics tracking
request_stats = {
    "total_requests": 0,
    "error_count": 0,
    "client_error_count": 0,
    "total_latency_ms": 0.0,
    "max_latency_ms": 0.0,
    "started_at": time.time(),
}


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    request_stats["total_requests"] += 1
    req_start = time.perf_counter()
    try:
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - req_start) * 1000.0
        request_stats["total_latency_ms"] += elapsed_ms
        if elapsed_ms > request_stats["max_latency_ms"]:
            request_stats["max_latency_ms"] = elapsed_ms
        if response.status_code >= 500:
            request_stats["error_count"] += 1
        elif response.status_code >= 400:
            request_stats["client_error_count"] += 1
        return response
    except Exception:
        elapsed_ms = (time.perf_counter() - req_start) * 1000.0
        request_stats["total_latency_ms"] += elapsed_ms
        if elapsed_ms > request_stats["max_latency_ms"]:
            request_stats["max_latency_ms"] = elapsed_ms
        request_stats["error_count"] += 1
        raise


# Include API v1 router
app.include_router(api_router, prefix="/api/v1")

# Mount WebSocket Real-Time Streaming endpoints (/ws/live and /api/v1/ws/live)
app.include_router(ws_router)
app.include_router(ws_router, prefix="/api/v1")


@app.get("/api/v1/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    """
    Deep health check endpoint verifying API runtime and live database connectivity.
    """
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Health check DB probe failed: {e}")
        db_status = "unhealthy"

    overall_status = "ok" if db_status == "healthy" else "degraded"
    return HealthResponse(
        status=overall_status,
        version="0.1.0",
        components={
            "api": "healthy",
            "database": db_status,
        },
        environment=settings.ENVIRONMENT,
    )


@app.get("/api/v1/ready")
def readiness_check(db: Session = Depends(get_db)):
    """
    Strict readiness probe returning HTTP 503 if database connectivity is unavailable.
    """
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Readiness probe DB check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "components": {"api": "healthy", "database": "unhealthy"}},
        )
    return {"status": "ready", "components": {"api": "healthy", "database": "healthy"}}


@app.get("/api/v1/metrics")
def get_metrics(current_user: User = Depends(get_current_superuser)):
    """
    Runtime observability metrics for platform monitoring (superuser-restricted).
    """
    total = request_stats["total_requests"]
    uptime_seconds = time.time() - request_stats["started_at"]
    avg_latency_ms = round(request_stats["total_latency_ms"] / total, 2) if total > 0 else 0.0
    error_rate_pct = round((request_stats["error_count"] / total) * 100.0, 2) if total > 0 else 0.0

    pool_metrics = {"dialect": engine.dialect.name}
    if hasattr(engine.pool, "size") and hasattr(engine.pool, "checkedout"):
        pool_metrics.update(
            {
                "size": engine.pool.size(),
                "checked_out": engine.pool.checkedout(),
                "overflow": engine.pool.overflow(),
            }
        )

    return {
        "total_requests": total,
        "error_count": request_stats["error_count"],
        "client_error_count": request_stats["client_error_count"],
        "error_rate_pct": error_rate_pct,
        "avg_latency_ms": avg_latency_ms,
        "max_latency_ms": round(request_stats["max_latency_ms"], 2),
        "uptime_seconds": round(uptime_seconds, 2),
        "environment": settings.ENVIRONMENT,
        "api_version": "0.1.0",
        "database_pool": pool_metrics,
        "websocket": connection_manager.get_metrics(),
    }


# Custom error handling
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = getattr(request.state, "request_id", "unknown")
    logger.error(f"Unhandled Exception [req_id={req_id}]: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal Server Error",
            "request_id": req_id,
        },
    )
