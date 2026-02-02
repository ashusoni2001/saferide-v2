"""
SafeRide V2 Configuration

Centralized configuration using Pydantic Settings for type-safe config management.
"""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ===========================================
    # Application Settings
    # ===========================================
    app_name: str = "SafeRide V2"
    app_version: str = "2.0.0"
    debug: bool = Field(default=False, description="Enable debug mode")
    environment: str = Field(default="development", description="Environment name")

    # ===========================================
    # Server Settings
    # ===========================================
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    workers: int = Field(default=1, description="Number of workers")

    # ===========================================
    # Audio Settings
    # ===========================================
    audio_sample_rate: int = Field(default=16000, description="Audio sample rate in Hz")
    audio_channels: int = Field(default=1, description="Number of audio channels")
    audio_chunk_ms: int = Field(default=100, description="Audio chunk duration in ms")
    audio_format: str = Field(default="int16", description="Audio format (int16, float32)")

    # ===========================================
    # ML Model Settings
    # ===========================================
    models_dir: Path = Field(
        default=Path("models"),
        description="Directory containing ML models"
    )

    # VAD Settings
    vad_model: str = Field(default="silero", description="VAD model (silero, ten)")
    vad_threshold: float = Field(default=0.5, description="VAD confidence threshold")
    vad_min_speech_ms: int = Field(default=250, description="Minimum speech duration in ms")
    vad_min_silence_ms: int = Field(default=100, description="Minimum silence duration in ms")

    # ASR Settings
    whisper_model: str = Field(default="small", description="Whisper model size")
    whisper_device: str = Field(default="cuda", description="Device for Whisper (cuda, cpu)")
    whisper_compute_type: str = Field(default="float16", description="Compute type")
    whisper_language: str = Field(default="hi", description="Default language code")

    # Speaker Embedding Settings
    speaker_model: str = Field(default="ecapa_tdnn", description="Speaker embedding model")
    speaker_embedding_dim: int = Field(default=192, description="Embedding dimension")
    speaker_similarity_threshold: float = Field(
        default=0.75,
        description="Cosine similarity threshold for speaker matching"
    )

    # Classification Settings
    classifier_model: str = Field(default="hingbert", description="Threat classifier model")
    classifier_device: str = Field(default="cuda", description="Device for classifier")

    # ===========================================
    # Pipeline Settings
    # ===========================================
    pipeline_max_queue_size: int = Field(default=100, description="Max queue size per stage")
    pipeline_timeout_ms: int = Field(default=5000, description="Pipeline stage timeout in ms")
    enable_noise_reduction: bool = Field(default=True, description="Enable RNNoise")
    enable_parallel_processing: bool = Field(default=True, description="Enable parallel RVFM+ASR")
    enable_pipeline_on_startup: bool = Field(
        default=False,
        description="Initialize ML pipeline on app startup (resource intensive)"
    )

    # ===========================================
    # WebSocket Settings
    # ===========================================
    ws_heartbeat_interval: int = Field(default=30, description="WebSocket heartbeat in seconds")
    ws_max_connections: int = Field(default=1000, description="Max concurrent WebSocket connections")
    ws_message_max_size: int = Field(default=1048576, description="Max WebSocket message size (1MB)")

    # ===========================================
    # Database Settings
    # ===========================================
    database_url: str = Field(
        default="sqlite+aiosqlite:///./saferide.db",
        description="Database connection URL"
    )
    database_pool_size: int = Field(default=5, description="Database connection pool size")
    database_max_overflow: int = Field(default=10, description="Max overflow connections")

    # ===========================================
    # Redis Settings
    # ===========================================
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis connection URL")
    redis_max_connections: int = Field(default=10, description="Redis max connections")
    redis_session_ttl: int = Field(default=86400, description="Session TTL in seconds (24h)")

    # ===========================================
    # Alert Settings
    # ===========================================
    alert_countdown_seconds: int = Field(default=30, description="Alert countdown before auto-trigger")
    alert_threat_threshold: float = Field(default=0.8, description="Threat score threshold for alert")

    # ===========================================
    # Logging Settings
    # ===========================================
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log format (json, text)")
    log_file: Optional[Path] = Field(default=None, description="Log file path")

    # ===========================================
    # Validators
    # ===========================================
    @field_validator("audio_sample_rate")
    @classmethod
    def validate_sample_rate(cls, v: int) -> int:
        if v not in [8000, 16000, 22050, 44100, 48000]:
            raise ValueError(f"Invalid sample rate: {v}")
        return v

    @field_validator("whisper_model")
    @classmethod
    def validate_whisper_model(cls, v: str) -> str:
        valid_models = ["tiny", "base", "small", "medium", "large-v2", "large-v3"]
        if v not in valid_models:
            raise ValueError(f"Invalid Whisper model: {v}. Must be one of {valid_models}")
        return v

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v_upper

    # ===========================================
    # Computed Properties
    # ===========================================
    @property
    def audio_chunk_samples(self) -> int:
        """Number of samples per audio chunk."""
        return int(self.audio_sample_rate * self.audio_chunk_ms / 1000)

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment.lower() == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
