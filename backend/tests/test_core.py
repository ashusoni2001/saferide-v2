"""
Unit Tests for Core Module

Tests for config, types, and exceptions.
"""

import pytest
from datetime import datetime

from src.core.config import Settings, get_settings
from src.core.types import (
    AudioFormat,
    ThreatLevel,
    RideStatus,
    SpeakerRole,
    AudioChunkData,
    TranscriptSegment,
    ThreatAssessment,
    SpeakerProfile,
    RideSession,
    PipelineEvent,
    EventType,
)
from src.core.exceptions import (
    SafeRideError,
    ConfigurationError,
    PipelineError,
    PipelineStageError,
    PipelineTimeoutError,
    ModelError,
    ModelNotFoundError,
    ModelLoadError,
    AudioError,
    AudioFormatError,
    SpeakerError,
    SpeakerNotEnrolledError,
    SpeakerEnrollmentError,
    APIError,
    ValidationError,
    NotFoundError,
    RideError,
    RideNotFoundError,
    RideStateError,
)


# ===========================================
# Config Tests
# ===========================================

class TestSettings:
    """Tests for Settings class."""

    def test_default_values(self):
        """Test default configuration values."""
        # Use _env_file=None to ignore .env file and test true defaults
        settings = Settings(_env_file=None)

        assert settings.app_name == "SafeRide V2"
        assert settings.app_version == "2.0.0"
        assert settings.debug is False
        assert settings.environment == "development"

    def test_audio_settings(self):
        """Test audio configuration defaults."""
        settings = Settings(_env_file=None)

        assert settings.audio_sample_rate == 16000
        assert settings.audio_channels == 1
        assert settings.audio_chunk_ms == 100

    def test_audio_chunk_samples_property(self):
        """Test computed audio_chunk_samples property."""
        settings = Settings(_env_file=None)

        # 16000 Hz * 100ms / 1000 = 1600 samples
        assert settings.audio_chunk_samples == 1600

    def test_is_production(self):
        """Test is_production property."""
        settings = Settings(_env_file=None, environment="production")
        assert settings.is_production is True
        assert settings.is_development is False

        settings = Settings(_env_file=None, environment="development")
        assert settings.is_production is False
        assert settings.is_development is True

    def test_get_settings_cached(self):
        """Test that get_settings returns cached instance."""
        settings1 = get_settings()
        settings2 = get_settings()

        assert settings1 is settings2

    def test_cors_origins_wildcard(self):
        """Test CORS origins wildcard default."""
        settings = Settings(_env_file=None)
        assert settings.cors_origins_list == ["*"]

    def test_cors_origins_multiple(self):
        """Test CORS origins with multiple domains."""
        settings = Settings(
            _env_file=None,
            cors_origins="https://app.example.com,https://admin.example.com",
        )
        assert settings.cors_origins_list == [
            "https://app.example.com",
            "https://admin.example.com",
        ]

    def test_cors_origins_with_spaces(self):
        """Test CORS origins trims whitespace around entries."""
        settings = Settings(
            _env_file=None,
            cors_origins="  https://a.com , https://b.com  ,  ",
        )
        assert settings.cors_origins_list == [
            "https://a.com",
            "https://b.com",
        ]

    def test_production_validator_unsafe_jwt(self):
        """Test production validator catches default JWT secret."""
        settings = Settings(
            _env_file=None,
            environment="production",
            jwt_secret="dev-secret-change-in-production",
        )
        issues = settings.validate_production_settings()
        assert any("JWT_SECRET" in i for i in issues)

    def test_production_validator_unsafe_cors(self):
        """Test production validator catches wildcard CORS."""
        settings = Settings(
            _env_file=None,
            environment="production",
            jwt_secret="a-real-production-secret-that-is-long-enough",
            cors_origins="*",
        )
        issues = settings.validate_production_settings()
        assert any("CORS" in i for i in issues)

    def test_production_validator_safe_config(self):
        """Test production validator passes with proper config."""
        settings = Settings(
            _env_file=None,
            environment="production",
            jwt_secret="a-real-production-secret-that-is-long-enough",
            cors_origins="https://app.saferide.com",
            google_client_id="123456789.apps.googleusercontent.com",
        )
        issues = settings.validate_production_settings()
        assert len(issues) == 0

    def test_dev_mode_no_validation_issues(self):
        """Test that dev mode returns no issues regardless of config."""
        settings = Settings(_env_file=None, environment="development")
        issues = settings.validate_production_settings()
        assert len(issues) == 0


# ===========================================
# Types Tests
# ===========================================

class TestEnums:
    """Tests for enum types."""

    def test_audio_format_values(self):
        """Test AudioFormat enum values."""
        assert AudioFormat.INT16.value == "int16"
        assert AudioFormat.FLOAT32.value == "float32"
        assert AudioFormat.PCM.value == "pcm"

    def test_threat_level_values(self):
        """Test ThreatLevel enum values."""
        assert ThreatLevel.SAFE.value == "safe"
        assert ThreatLevel.CRITICAL.value == "critical"

    def test_ride_status_values(self):
        """Test RideStatus enum values."""
        assert RideStatus.PENDING.value == "pending"
        assert RideStatus.ACTIVE.value == "active"
        assert RideStatus.COMPLETED.value == "completed"

    def test_speaker_role_values(self):
        """Test SpeakerRole enum values."""
        assert SpeakerRole.PASSENGER.value == "passenger"
        assert SpeakerRole.DRIVER.value == "driver"
        assert SpeakerRole.UNKNOWN.value == "unknown"


class TestAudioChunkData:
    """Tests for AudioChunkData dataclass."""

    def test_creation(self):
        """Test AudioChunkData creation."""
        chunk = AudioChunkData(
            data=b"\x00" * 3200,  # 1600 samples * 2 bytes
            sample_rate=16000,
        )

        assert chunk.sample_rate == 16000
        assert chunk.channels == 1
        assert chunk.format == AudioFormat.INT16

    def test_duration_calculation(self):
        """Test automatic duration calculation."""
        # 1600 samples at 16000 Hz = 100ms
        chunk = AudioChunkData(
            data=b"\x00" * 3200,  # 1600 samples * 2 bytes
            sample_rate=16000,
        )

        assert chunk.duration_ms == 100.0

    def test_num_samples_property(self):
        """Test num_samples property."""
        chunk = AudioChunkData(
            data=b"\x00" * 3200,  # 1600 samples
            sample_rate=16000,
        )

        assert chunk.num_samples == 1600


class TestTranscriptSegment:
    """Tests for TranscriptSegment dataclass."""

    def test_creation(self):
        """Test TranscriptSegment creation."""
        segment = TranscriptSegment(
            text="Hello world",
            start_time=0.0,
            end_time=1.5,
            speaker_id="speaker-1",
            confidence=0.95,
        )

        assert segment.text == "Hello world"
        assert segment.duration == 1.5

    def test_duration_property(self):
        """Test duration property calculation."""
        segment = TranscriptSegment(
            text="Test",
            start_time=5.0,
            end_time=7.5,
        )

        assert segment.duration == 2.5


class TestThreatAssessment:
    """Tests for ThreatAssessment dataclass."""

    def test_creation(self):
        """Test ThreatAssessment creation."""
        assessment = ThreatAssessment(
            level=ThreatLevel.HIGH,
            score=0.85,
            confidence=0.9,
            categories=["verbal_abuse"],
        )

        assert assessment.level == ThreatLevel.HIGH
        assert assessment.score == 0.85

    def test_should_alert_high_score(self):
        """Test should_alert with high score."""
        assessment = ThreatAssessment(
            level=ThreatLevel.MEDIUM,
            score=0.85,
            confidence=0.9,
        )

        assert assessment.should_alert(threshold=0.8) is True

    def test_should_alert_critical_level(self):
        """Test should_alert with critical level."""
        assessment = ThreatAssessment(
            level=ThreatLevel.CRITICAL,
            score=0.5,  # Low score but critical level
            confidence=0.9,
        )

        assert assessment.should_alert() is True

    def test_should_not_alert(self):
        """Test should_alert returns False for safe content."""
        assessment = ThreatAssessment(
            level=ThreatLevel.SAFE,
            score=0.1,
            confidence=0.9,
        )

        assert assessment.should_alert() is False


class TestSpeakerProfile:
    """Tests for SpeakerProfile dataclass."""

    def test_creation(self):
        """Test SpeakerProfile creation."""
        profile = SpeakerProfile(
            role=SpeakerRole.PASSENGER,
            name="Test User",
        )

        assert profile.role == SpeakerRole.PASSENGER
        assert profile.name == "Test User"
        assert profile.is_enrolled is False

    def test_is_enrolled_with_embedding(self):
        """Test is_enrolled with valid embedding."""
        profile = SpeakerProfile(
            embedding=[0.1] * 192,
        )

        assert profile.is_enrolled is True

    def test_is_enrolled_without_embedding(self):
        """Test is_enrolled without embedding."""
        profile = SpeakerProfile()

        assert profile.is_enrolled is False


class TestRideSession:
    """Tests for RideSession dataclass."""

    def test_creation(self):
        """Test RideSession creation."""
        session = RideSession()

        assert session.status == RideStatus.PENDING
        assert session.max_threat_level == ThreatLevel.SAFE

    def test_max_threat_level_with_history(self):
        """Test max_threat_level with threat history."""
        session = RideSession(
            threat_history=[
                ThreatAssessment(level=ThreatLevel.LOW, score=0.3, confidence=0.9),
                ThreatAssessment(level=ThreatLevel.HIGH, score=0.8, confidence=0.9),
                ThreatAssessment(level=ThreatLevel.MEDIUM, score=0.5, confidence=0.9),
            ]
        )

        assert session.max_threat_level == ThreatLevel.HIGH


# ===========================================
# Exception Tests
# ===========================================

class TestSafeRideError:
    """Tests for base SafeRideError."""

    def test_creation(self):
        """Test SafeRideError creation."""
        error = SafeRideError("Test error", code="TEST_ERROR")

        assert error.message == "Test error"
        assert error.code == "TEST_ERROR"

    def test_to_dict(self):
        """Test to_dict method."""
        error = SafeRideError(
            "Test error",
            code="TEST_ERROR",
            details={"key": "value"},
        )

        result = error.to_dict()

        assert result["error"] == "TEST_ERROR"
        assert result["message"] == "Test error"
        assert result["details"]["key"] == "value"


class TestPipelineErrors:
    """Tests for pipeline-related errors."""

    def test_pipeline_error(self):
        """Test PipelineError."""
        error = PipelineError("Pipeline failed", stage="vad")

        assert error.stage == "vad"
        assert error.recoverable is True

    def test_pipeline_stage_error(self):
        """Test PipelineStageError."""
        error = PipelineStageError("asr", "Inference failed")

        assert "asr" in error.message
        assert error.code == "PIPELINE_STAGE_ERROR"

    def test_pipeline_timeout_error(self):
        """Test PipelineTimeoutError."""
        error = PipelineTimeoutError("asr", 5000)

        assert error.details["timeout_ms"] == 5000


class TestModelErrors:
    """Tests for model-related errors."""

    def test_model_not_found_error(self):
        """Test ModelNotFoundError."""
        error = ModelNotFoundError("whisper", "/models/whisper.pt")

        assert error.model_name == "whisper"
        assert error.details["path"] == "/models/whisper.pt"

    def test_model_load_error(self):
        """Test ModelLoadError."""
        error = ModelLoadError("whisper", "CUDA out of memory")

        assert "whisper" in error.message
        assert error.code == "MODEL_LOAD_ERROR"


class TestSpeakerErrors:
    """Tests for speaker-related errors."""

    def test_speaker_not_enrolled_error(self):
        """Test SpeakerNotEnrolledError."""
        error = SpeakerNotEnrolledError("speaker-123")

        assert error.speaker_id == "speaker-123"
        assert "enrollment" in error.message.lower()

    def test_speaker_enrollment_error(self):
        """Test SpeakerEnrollmentError."""
        error = SpeakerEnrollmentError("Invalid audio", speaker_id="speaker-123")

        assert error.details["reason"] == "Invalid audio"


class TestAPIErrors:
    """Tests for API-related errors."""

    def test_validation_error(self):
        """Test ValidationError."""
        error = ValidationError("Invalid email format", field="email")

        assert error.status_code == 400
        assert error.details["field"] == "email"

    def test_not_found_error(self):
        """Test NotFoundError."""
        error = NotFoundError("Ride", "ride-123")

        assert error.status_code == 404
        assert "ride-123" in error.message


class TestRideErrors:
    """Tests for ride-related errors."""

    def test_ride_not_found_error(self):
        """Test RideNotFoundError."""
        error = RideNotFoundError("ride-123")

        assert error.ride_id == "ride-123"

    def test_ride_state_error(self):
        """Test RideStateError."""
        error = RideStateError("ride-123", "completed", "start")

        assert "completed" in error.message
        assert "start" in error.message
