"""
API Routes

FastAPI routers for REST and WebSocket endpoints.
"""

from .rides import router as rides_router
from .speakers import router as speakers_router
from .alerts import router as alerts_router
from .websocket import router as websocket_router, get_connection_manager, setup_pipeline_callbacks

__all__ = [
    "rides_router",
    "speakers_router",
    "alerts_router",
    "websocket_router",
    "get_connection_manager",
    "setup_pipeline_callbacks",
]
