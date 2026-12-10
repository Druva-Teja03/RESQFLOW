from fastapi import APIRouter

from app.api.v1 import (
    agents,
    analytics_events,
    auth,
    dashboard,
    disasters,
    inventory,
    logistics,
    requests,
    simulations,
    suppliers,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(disasters.router)
api_router.include_router(requests.router)
api_router.include_router(inventory.router)
api_router.include_router(suppliers.router)
api_router.include_router(logistics.router)
api_router.include_router(agents.router)
api_router.include_router(simulations.router)
api_router.include_router(analytics_events.router)
