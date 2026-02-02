"""
SafeRide V2 Core Module

Core utilities including configuration, logging, types, and exceptions.
"""

from .config import settings, Settings
from .logging import setup_logging, get_logger
from .types import (
    AudioFormat,
    ThreatLevel,
    RideStatus,
    SpeakerRole,
    AudioChunkData,
    TranscriptSegment,
    ThreatAssessment,
    SpeakerProfile,
)
from .exceptions import (
    SafeRideError,
    ConfigurationError,
    PipelineError,
    ModelError,
    AudioError,
    SpeakerError,
    APIError,
)

__all__ = [
    # Config
    "settings",
    "Settings",
    # Logging
    "setup_logging",
    "get_logger",
    # Types
    "AudioFormat",
    "ThreatLevel",
    "RideStatus",
    "SpeakerRole",
    "AudioChunkData",
    "TranscriptSegment",
    "ThreatAssessment",
    "SpeakerProfile",
    # Exceptions
    "SafeRideError",
    "ConfigurationError",
    "PipelineError",
    "ModelError",
    "AudioError",
    "SpeakerError",
    "APIError",
]
