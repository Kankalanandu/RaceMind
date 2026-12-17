from fastapi import APIRouter

from src.api.v1.endpoints import (
    admin,
    analytics,
    auth,
    championships,
    drivers,
    events,
    live,
    models,
    predictions,
    research,
    simulation,
    strategy,
    telemetry,
    users,
)

api_router = APIRouter()
api_router.include_router(championships.router)
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(drivers.router, prefix="/drivers", tags=["drivers"])
api_router.include_router(events.router)
api_router.include_router(analytics.router)
api_router.include_router(telemetry.router)
api_router.include_router(live.router)
api_router.include_router(models.router)
api_router.include_router(predictions.router)
api_router.include_router(simulation.router)
api_router.include_router(admin.router)
api_router.include_router(research.router)
api_router.include_router(strategy.router)
