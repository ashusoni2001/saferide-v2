"""
API Routes

FastAPI routers for REST and WebSocket endpoints.
"""

from .auth import router as auth_router
from .rides import router as rides_router
from .speakers import router as speakers_router
from .alerts import router as alerts_router
from .emergency_contacts import router as emergency_contacts_router
from .websocket import router as websocket_router, get_connection_manager, setup_pipeline_callbacks

__all__ = [
    "auth_router",
    "rides_router",
    "speakers_router",
    "alerts_router",
    "emergency_contacts_router",
    "websocket_router",
    "get_connection_manager",
    "setup_pipeline_callbacks",
]
