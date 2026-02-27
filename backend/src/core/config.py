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
    whisper_model: str = Field(default="large-v3-turbo", description="Whisper model size")
    whisper_device: str = Field(default="cuda", description="Device for Whisper (cuda, cpu)")
    whisper_compute_type: str = Field(default="float16", description="Compute type")
    whisper_language: str = Field(default="", description="Language code (empty = auto-detect)")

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
    classifier_model_path: str = Field(
        default="threat_classifier",
        description="Path to fine-tuned threat classifier (relative to models_dir)"
    )
    # Classifier backend selection: "hingbert" (BERT), "llama" (Ollama LLM), "dual" (both for evaluation)
    classifier_backend: str = Field(
        default="hingbert",
        description="Classifier backend: 'hingbert' (BERT), 'llama' (Ollama LLM), or 'dual' (parallel evaluation)"
    )
    # Ollama settings for Llama classifier
    llama_model_name: str = Field(
        default="saferide-llama:latest",
        description="Ollama model name for Llama classifier"
    )
    ollama_url: str = Field(
        default="http://localhost:11434",
        description="Ollama API URL"
    )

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

    # Music Filter Settings
    enable_music_filter: bool = Field(
        default=True,
        description="Enable music vs speech discrimination between VAD and ASR"
    )
    music_confidence_threshold: float = Field(
        default=0.65,
        description="Music score threshold (0-1). Segments scoring above this are rejected as music."
    )

    # Phase 4: Hybrid Transcript Path
    # Controls where ASR transcripts come from:
    #   "server" — always run server-side Whisper (ignore mobile transcripts)
    #   "client" — use mobile transcript only (skip Whisper entirely)
    #   "both"   — prefer mobile transcript if available, fallback to Whisper
    transcript_source: str = Field(
        default="both",
        description="Transcript source: 'server', 'client', or 'both' (prefer client, fallback to server)"
    )
    # How long ASRStage waits for a mobile transcript before falling back
    # to Whisper. Mobile Whisper tiny takes ~300-500ms, plus network latency.
    # Set higher for slow phones/networks, lower for faster response.
    hybrid_transcript_timeout_ms: int = Field(
        default=1500,
        description="Max wait (ms) for client transcript before Whisper fallback"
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
    # JWT Authentication Settings
    # ===========================================
    jwt_secret: str = Field(
        default="dev-secret-change-in-production",
        description="JWT signing secret key"
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_expiry_seconds: int = Field(default=86400, description="JWT token expiry (24h)")

    # Google OAuth
    google_client_id: str = Field(
        default="",
        description="Google OAuth client ID for ID token verification"
    )

    # JWT Token Lifetimes (used by auth router)
    jwt_access_expiry_seconds: int = Field(
        default=3600,
        description="Access token expiry in seconds (1 hour)"
    )
    jwt_refresh_expiry_days: int = Field(
        default=30,
        description="Refresh token expiry in days"
    )

    # ===========================================
    # CORS Settings
    # ===========================================
    cors_origins: str = Field(
        default="*",
        description="Comma-separated list of allowed CORS origins. '*' for dev only."
    )

    # ===========================================
    # Alert Settings
    # ===========================================
    alert_countdown_seconds: int = Field(default=30, description="Alert countdown before auto-trigger")
    alert_threat_threshold: float = Field(default=0.8, description="Threat score threshold for alert")

    # ===========================================
    # Notification Settings
    # ===========================================
    notification_backend: str = Field(default="console", description="Notification backend (console, twilio, fcm)")
    notification_enabled: bool = Field(default=True, description="Enable notifications on alerts")

    # Twilio SMS
    twilio_account_sid: str = Field(default="", description="Twilio Account SID")
    twilio_auth_token: str = Field(default="", description="Twilio Auth Token")
    twilio_phone_number: str = Field(default="", description="Twilio sender phone number")

    # Firebase Cloud Messaging
    fcm_credentials_path: str = Field(default="", description="Path to FCM service account JSON")
    fcm_project_id: str = Field(default="", description="Firebase project ID")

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
        valid_models = ["tiny", "base", "small", "medium", "large-v2", "large-v3", "large-v3-turbo", "turbo"]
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

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def validate_production_settings(self) -> list[str]:
        """Validate settings are safe for production. Call at startup."""
        issues = []
        if self.is_production:
            if self.jwt_secret in ("dev-secret-change-in-production",):
                issues.append("JWT_SECRET must be changed for production")
            if len(self.jwt_secret) < 32:
                issues.append("JWT_SECRET must be at least 32 characters")
            if self.cors_origins.strip() == "*":
                issues.append("CORS_ORIGINS should not be '*' in production")
            if not self.google_client_id:
                issues.append("GOOGLE_CLIENT_ID must be set for production")
        return issues


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
