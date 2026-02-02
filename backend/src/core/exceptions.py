"""
SafeRide V2 Exceptions

Custom exception classes for error handling throughout the application.
"""

from typing import Any, Optional


class SafeRideError(Exception):
    """Base exception for all SafeRide errors."""

    def __init__(
        self,
        message: str,
        code: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ):
        """
        Initialize SafeRide error.

        Args:
            message: Human-readable error message
            code: Optional error code for programmatic handling
            details: Optional additional error details
        """
        super().__init__(message)
        self.message = message
        self.code = code or self.__class__.__name__
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        """Convert error to dictionary for API responses."""
        return {
            "error": self.code,
            "message": self.message,
            "details": self.details,
        }

    def __str__(self) -> str:
        if self.details:
            return f"{self.code}: {self.message} - {self.details}"
        return f"{self.code}: {self.message}"


# ===========================================
# Configuration Errors
# ===========================================

class ConfigurationError(SafeRideError):
    """Error in application configuration."""

    def __init__(self, message: str, config_key: Optional[str] = None):
        super().__init__(
            message=message,
            code="CONFIGURATION_ERROR",
            details={"config_key": config_key} if config_key else None,
        )


class EnvironmentError(ConfigurationError):
    """Missing or invalid environment variable."""

    def __init__(self, variable: str):
        super().__init__(
            message=f"Required environment variable not set: {variable}",
            config_key=variable,
        )
        self.code = "ENVIRONMENT_ERROR"


# ===========================================
# Pipeline Errors
# ===========================================

class PipelineError(SafeRideError):
    """Error in audio processing pipeline."""

    def __init__(
        self,
        message: str,
        stage: Optional[str] = None,
        recoverable: bool = True,
    ):
        super().__init__(
            message=message,
            code="PIPELINE_ERROR",
            details={"stage": stage, "recoverable": recoverable},
        )
        self.stage = stage
        self.recoverable = recoverable


class PipelineStageError(PipelineError):
    """Error in a specific pipeline stage."""

    def __init__(self, stage: str, message: str, recoverable: bool = True):
        super().__init__(
            message=f"Stage '{stage}' error: {message}",
            stage=stage,
            recoverable=recoverable,
        )
        self.code = "PIPELINE_STAGE_ERROR"


class PipelineTimeoutError(PipelineError):
    """Pipeline stage timed out."""

    def __init__(self, stage: str, timeout_ms: int):
        super().__init__(
            message=f"Stage '{stage}' timed out after {timeout_ms}ms",
            stage=stage,
            recoverable=True,
        )
        self.code = "PIPELINE_TIMEOUT"
        self.details["timeout_ms"] = timeout_ms


# ===========================================
# Model Errors
# ===========================================

class ModelError(SafeRideError):
    """Error related to ML models."""

    def __init__(
        self,
        message: str,
        model_name: Optional[str] = None,
        model_type: Optional[str] = None,
    ):
        super().__init__(
            message=message,
            code="MODEL_ERROR",
            details={"model_name": model_name, "model_type": model_type},
        )
        self.model_name = model_name
        self.model_type = model_type


class ModelNotFoundError(ModelError):
    """Model file not found."""

    def __init__(self, model_name: str, path: str):
        super().__init__(
            message=f"Model '{model_name}' not found at path: {path}",
            model_name=model_name,
        )
        self.code = "MODEL_NOT_FOUND"
        self.details["path"] = path


class ModelLoadError(ModelError):
    """Failed to load model."""

    def __init__(self, model_name: str, reason: str):
        super().__init__(
            message=f"Failed to load model '{model_name}': {reason}",
            model_name=model_name,
        )
        self.code = "MODEL_LOAD_ERROR"
        self.details["reason"] = reason


class ModelInferenceError(ModelError):
    """Error during model inference."""

    def __init__(self, model_name: str, reason: str):
        super().__init__(
            message=f"Inference error in model '{model_name}': {reason}",
            model_name=model_name,
        )
        self.code = "MODEL_INFERENCE_ERROR"
        self.details["reason"] = reason


# ===========================================
# Audio Errors
# ===========================================

class AudioError(SafeRideError):
    """Error related to audio processing."""

    def __init__(self, message: str, audio_details: Optional[dict] = None):
        super().__init__(
            message=message,
            code="AUDIO_ERROR",
            details=audio_details or {},
        )


class AudioFormatError(AudioError):
    """Invalid audio format."""

    def __init__(
        self,
        message: str,
        expected_format: Optional[str] = None,
        received_format: Optional[str] = None,
    ):
        details = {}
        if expected_format:
            details["expected"] = expected_format
        if received_format:
            details["received"] = received_format
        super().__init__(message=message, audio_details=details)
        self.code = "AUDIO_FORMAT_ERROR"


class AudioCaptureError(AudioError):
    """Error capturing audio."""

    def __init__(self, reason: str):
        super().__init__(
            message=f"Audio capture failed: {reason}",
            audio_details={"reason": reason},
        )
        self.code = "AUDIO_CAPTURE_ERROR"


# ===========================================
# Speaker Errors
# ===========================================

class SpeakerError(SafeRideError):
    """Error related to speaker identification."""

    def __init__(self, message: str, speaker_id: Optional[str] = None):
        super().__init__(
            message=message,
            code="SPEAKER_ERROR",
            details={"speaker_id": speaker_id} if speaker_id else {},
        )
        self.speaker_id = speaker_id


class SpeakerNotEnrolledError(SpeakerError):
    """Speaker not enrolled."""

    def __init__(self, speaker_id: Optional[str] = None):
        super().__init__(
            message="Speaker not enrolled. Please complete voice enrollment first.",
            speaker_id=speaker_id,
        )
        self.code = "SPEAKER_NOT_ENROLLED"


class SpeakerEnrollmentError(SpeakerError):
    """Error during speaker enrollment."""

    def __init__(self, reason: str, speaker_id: Optional[str] = None):
        super().__init__(
            message=f"Speaker enrollment failed: {reason}",
            speaker_id=speaker_id,
        )
        self.code = "SPEAKER_ENROLLMENT_ERROR"
        self.details["reason"] = reason


class SpeakerIdentificationError(SpeakerError):
    """Error during speaker identification."""

    def __init__(self, reason: str):
        super().__init__(message=f"Speaker identification failed: {reason}")
        self.code = "SPEAKER_IDENTIFICATION_ERROR"
        self.details["reason"] = reason


# ===========================================
# API Errors
# ===========================================

class APIError(SafeRideError):
    """Error in API layer."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: Optional[str] = None,
    ):
        super().__init__(
            message=message,
            code=error_code or "API_ERROR",
            details={"status_code": status_code},
        )
        self.status_code = status_code


class ValidationError(APIError):
    """Request validation error."""

    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(message=message, status_code=400, error_code="VALIDATION_ERROR")
        if field:
            self.details["field"] = field


class AuthenticationError(APIError):
    """Authentication failed."""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(message=message, status_code=401, error_code="AUTHENTICATION_ERROR")


class AuthorizationError(APIError):
    """Authorization failed."""

    def __init__(self, message: str = "Permission denied"):
        super().__init__(message=message, status_code=403, error_code="AUTHORIZATION_ERROR")


class NotFoundError(APIError):
    """Resource not found."""

    def __init__(self, resource: str, identifier: Optional[str] = None):
        message = f"{resource} not found"
        if identifier:
            message = f"{resource} with id '{identifier}' not found"
        super().__init__(message=message, status_code=404, error_code="NOT_FOUND")
        self.details["resource"] = resource
        if identifier:
            self.details["identifier"] = identifier


class ConflictError(APIError):
    """Resource conflict."""

    def __init__(self, message: str):
        super().__init__(message=message, status_code=409, error_code="CONFLICT")


# ===========================================
# Ride Errors
# ===========================================

class RideError(SafeRideError):
    """Error related to ride management."""

    def __init__(self, message: str, ride_id: Optional[str] = None):
        super().__init__(
            message=message,
            code="RIDE_ERROR",
            details={"ride_id": ride_id} if ride_id else {},
        )
        self.ride_id = ride_id


class RideNotFoundError(RideError):
    """Ride not found."""

    def __init__(self, ride_id: str):
        super().__init__(message=f"Ride '{ride_id}' not found", ride_id=ride_id)
        self.code = "RIDE_NOT_FOUND"


class RideStateError(RideError):
    """Invalid ride state transition."""

    def __init__(
        self,
        ride_id: str,
        current_state: str,
        attempted_action: str,
    ):
        super().__init__(
            message=f"Cannot {attempted_action} ride in '{current_state}' state",
            ride_id=ride_id,
        )
        self.code = "RIDE_STATE_ERROR"
        self.details["current_state"] = current_state
        self.details["attempted_action"] = attempted_action


# ===========================================
# WebSocket Errors
# ===========================================

class WebSocketError(SafeRideError):
    """Error in WebSocket communication."""

    def __init__(self, message: str, connection_id: Optional[str] = None):
        super().__init__(
            message=message,
            code="WEBSOCKET_ERROR",
            details={"connection_id": connection_id} if connection_id else {},
        )


class WebSocketConnectionError(WebSocketError):
    """WebSocket connection failed."""

    def __init__(self, reason: str, connection_id: Optional[str] = None):
        super().__init__(
            message=f"WebSocket connection failed: {reason}",
            connection_id=connection_id,
        )
        self.code = "WEBSOCKET_CONNECTION_ERROR"
        self.details["reason"] = reason
