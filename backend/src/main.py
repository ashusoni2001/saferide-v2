"""
SafeRide V2 - Main Entry Point

Real-time passenger safety monitoring system.
"""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from src.core import (
    settings,
    setup_logging,
    get_logger,
    SafeRideError,
    APIError,
)

# Setup logging
setup_logging(
    level=settings.log_level,
    log_format=settings.log_format,
    log_file=settings.log_file,
)

logger = get_logger(__name__)


# Global state for pipeline and notification service (set during startup)
_pipeline = None
_notification_service = None


def get_pipeline():
    """Get the global pipeline instance."""
    return _pipeline


def get_notification_service():
    """Get the global notification service instance."""
    return _notification_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown."""
    global _pipeline, _notification_service

    logger.info(
        f"Starting {settings.app_name} v{settings.app_version}",
        extra={
            "environment": settings.environment,
            "debug": settings.debug,
        },
    )

    # Validate production settings
    issues = settings.validate_production_settings()
    for issue in issues:
        logger.error(f"PRODUCTION CONFIG ERROR: {issue}")
    if issues and settings.is_production:
        raise RuntimeError(f"Unsafe production config: {'; '.join(issues)}")

    # Startup tasks
    try:
        # Create required directories
        Path("logs").mkdir(exist_ok=True)
        settings.models_dir.mkdir(exist_ok=True)

        # Initialize database
        from src.db import init_db
        await init_db()
        logger.info("Database initialized")

        # Initialize notification service
        from src.services.notification import (
            NotificationService,
            ConsoleNotificationBackend,
            TwilioSMSBackend,
            FCMBackend,
        )

        backends = []
        if settings.notification_enabled:
            backend_name = settings.notification_backend.lower()
            if backend_name == "twilio":
                backends.append(TwilioSMSBackend())
            elif backend_name == "fcm":
                backends.append(FCMBackend())
            elif backend_name == "all":
                backends.extend([TwilioSMSBackend(), FCMBackend()])

            # Always include console backend for logging visibility
            backends.append(ConsoleNotificationBackend())

        _notification_service = NotificationService(backends)
        logger.info(
            "Notification service initialized",
            extra={"backends": [type(b).__name__ for b in backends]},
        )

        # Initialize ML pipeline (optional, can be deferred)
        if settings.enable_pipeline_on_startup:
            try:
                from src.pipeline import create_pipeline
                from src.api import setup_pipeline_callbacks

                _pipeline = await create_pipeline(
                    enable_noise_reduction=settings.enable_noise_reduction,
                )
                await _pipeline.start()

                # Setup WebSocket callbacks
                setup_pipeline_callbacks(_pipeline)

                # Share ECAPA model with speakers API to avoid duplicate loading
                from src.api.speakers import set_shared_speaker_encoder
                set_shared_speaker_encoder(_pipeline.rvfm_stage.model)

                logger.info("ML pipeline initialized and started")
            except Exception as e:
                logger.warning(f"Pipeline initialization deferred: {e}")
                _pipeline = None

        logger.info("Application startup complete")

    except Exception as e:
        logger.error(f"Startup failed: {e}")
        raise

    yield

    # Shutdown tasks
    logger.info("Shutting down application...")

    try:
        # Stop pipeline
        if _pipeline:
            await _pipeline.stop()
            logger.info("Pipeline stopped")

        # Close database
        from src.db import close_db
        await close_db()
        logger.info("Database connections closed")

    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

    logger.info("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="Real-time passenger safety monitoring with sub-2-second threat detection",
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
)

# ===========================================
# Rate Limiting (60 requests/minute per IP)
# ===========================================
limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# ===========================================
# Middleware
# ===========================================

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests."""
    import time

    start_time = time.perf_counter()

    response = await call_next(request)

    duration_ms = (time.perf_counter() - start_time) * 1000

    logger.info(
        f"{request.method} {request.url.path}",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": round(duration_ms, 2),
            "client_ip": request.client.host if request.client else None,
        },
    )

    return response


# ===========================================
# Exception Handlers
# ===========================================

@app.exception_handler(SafeRideError)
async def saferide_error_handler(request: Request, exc: SafeRideError):
    """Handle SafeRide custom exceptions."""
    logger.warning(
        f"SafeRide error: {exc.message}",
        extra={"error_code": exc.code, "details": exc.details},
    )

    status_code = exc.status_code if isinstance(exc, APIError) else 500

    return JSONResponse(
        status_code=status_code,
        content=exc.to_dict(),
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(
        f"Unexpected error: {exc}",
        extra={"path": request.url.path, "method": request.method},
        exc_info=True,
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_ERROR",
            "message": "An unexpected error occurred" if settings.is_production else str(exc),
        },
    )


# ===========================================
# Core Routes
# ===========================================

@app.get("/")
async def root():
    """Root endpoint - service info."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "environment": settings.environment,
    }


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    pipeline = get_pipeline()

    # Check pipeline status
    pipeline_status = "not_initialized"
    models_status = {
        "vad": {"status": "not_loaded"},
        "asr": {"status": "not_loaded"},
        "speaker_encoder": {"status": "not_loaded"},
        "classifier": {"status": "not_loaded"},
        "noise_reduction": {"status": "not_loaded"},
    }

    if pipeline:
        pipeline_status = "running" if pipeline.is_running else "stopped"
        status_info = pipeline.get_status()
        stages = status_info.get("stages", {})

        if "vad" in stages:
            models_status["vad"]["status"] = "loaded" if stages["vad"].get("loaded") else "not_loaded"
        if "asr" in stages:
            models_status["asr"]["status"] = "loaded" if stages["asr"].get("loaded") else "not_loaded"
        if "rvfm" in stages:
            models_status["speaker_encoder"]["status"] = "loaded" if stages["rvfm"].get("loaded") else "not_loaded"
        if "classifier" in stages:
            models_status["classifier"]["status"] = "loaded" if stages["classifier"].get("loaded") else "not_loaded"
        if "noise_reduction" in stages:
            models_status["noise_reduction"]["status"] = "loaded" if stages["noise_reduction"].get("loaded") else "not_loaded"

    # Check WebSocket connections
    from src.api import get_connection_manager
    ws_stats = get_connection_manager().get_connection_stats()

    return {
        "status": "healthy",
        "version": settings.app_version,
        "components": {
            "api": {"status": "up"},
            "database": {"status": "configured"},
            "redis": {"status": "not_configured"},
            "pipeline": {"status": pipeline_status},
            "models": models_status,
            "websocket": {
                "status": "up",
                "connections": ws_stats["total_connections"],
                "active_rides": ws_stats["active_rides"],
            },
        },
    }


@app.get("/config")
async def get_config():
    """Get non-sensitive configuration (development only)."""
    if settings.is_production:
        return {"error": "Not available in production"}

    return {
        "audio": {
            "sample_rate": settings.audio_sample_rate,
            "channels": settings.audio_channels,
            "chunk_ms": settings.audio_chunk_ms,
        },
        "models": {
            "vad": settings.vad_model,
            "whisper": settings.whisper_model,
            "speaker": settings.speaker_model,
            "classifier": settings.classifier_model,
        },
        "pipeline": {
            "max_queue_size": settings.pipeline_max_queue_size,
            "timeout_ms": settings.pipeline_timeout_ms,
            "noise_reduction": settings.enable_noise_reduction,
            "parallel_processing": settings.enable_parallel_processing,
        },
    }


# ===========================================
# API Routers
# ===========================================

from src.api import (
    auth_router,
    rides_router,
    speakers_router,
    alerts_router,
    emergency_contacts_router,
    websocket_router,
)

app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(rides_router, prefix="/api/v1/rides", tags=["rides"])
app.include_router(speakers_router, prefix="/api/v1/speakers", tags=["speakers"])
app.include_router(alerts_router, prefix="/api/v1/rides", tags=["alerts"])
app.include_router(emergency_contacts_router, prefix="/api/v1/users", tags=["emergency_contacts"])
app.include_router(websocket_router, prefix="/ws", tags=["websocket"])


# ===========================================
# Entry Point
# ===========================================

def main():
    """Run the application using uvicorn."""
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.is_development,
        workers=settings.workers if settings.is_production else 1,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
