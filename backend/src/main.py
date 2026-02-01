"""
SafeRide V2 - Main Entry Point

Real-time passenger safety monitoring system.
"""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

# Configure logging
logger.add(
    "logs/saferide_{time}.log",
    rotation="100 MB",
    retention="7 days",
    level="INFO",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting SafeRide V2 Backend...")

    # TODO: Initialize ML models
    # TODO: Initialize audio pipeline
    # TODO: Load speaker profiles

    yield

    logger.info("Shutting down SafeRide V2 Backend...")
    # TODO: Cleanup resources


app = FastAPI(
    title="SafeRide V2 API",
    description="Real-time passenger safety monitoring with sub-2-second threat detection",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "service": "SafeRide V2",
        "status": "running",
        "version": "2.0.0",
    }


@app.get("/health")
async def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "components": {
            "api": "up",
            "pipeline": "not_initialized",  # TODO: Check pipeline status
            "models": "not_loaded",  # TODO: Check model status
        },
    }


# TODO: Import and include routers
# from src.api import audio_router, trips_router, speakers_router
# app.include_router(audio_router, prefix="/api/v1/audio", tags=["audio"])
# app.include_router(trips_router, prefix="/api/v1/trips", tags=["trips"])
# app.include_router(speakers_router, prefix="/api/v1/speakers", tags=["speakers"])


def main():
    """Run the application."""
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
