from fastapi import APIRouter

api_router = APIRouter()

from . import mobile_congestion  # noqa

# Import and include all endpoint routers here
from .endpoints import destinations, indicators, indicators_v2, travel_booking  # noqa

# Include API version 1 endpoints
v1_router = APIRouter()
v1_router.include_router(indicators.router, prefix="/indicators", tags=["indicators"])
v1_router.include_router(destinations.router, prefix="/destinations", tags=["destinations"])
v1_router.include_router(travel_booking.router, prefix="/travel-booking", tags=["travel-booking"])
v1_router.include_router(mobile_congestion.router)

# Include API version 2 endpoints
v2_router = APIRouter()
v2_router.include_router(indicators_v2.router, prefix="/indicators", tags=["indicators_v2"])

# Mount versioned routers
api_router.include_router(v1_router, prefix="/v1")
api_router.include_router(v2_router, prefix="/v2")
