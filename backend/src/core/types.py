"""
SafeRide V2 Types

Core data types, enums, and dataclasses used throughout the application.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any, Optional
import uuid


# ===========================================
# Enums
# ===========================================

class AudioFormat(str, Enum):
    """Supported audio formats."""

    INT16 = "int16"
    FLOAT32 = "float32"
    PCM = "pcm"


class ThreatLevel(str, Enum):
    """Threat assessment levels."""

    SAFE = "safe"           # Green - No threat detected
    LOW = "low"             # Yellow-green - Minor concern
    MEDIUM = "medium"       # Yellow - Moderate concern
    HIGH = "high"           # Orange - Significant threat
    CRITICAL = "critical"   # Red - Immediate danger


class RideStatus(str, Enum):
    """Ride lifecycle status."""

    PENDING = "pending"         # Ride created, not started
    ENROLLING = "enrolling"     # Speaker enrollment in progress
    ACTIVE = "active"           # Ride in progress
    PAUSED = "paused"           # Temporarily paused
    ALERT = "alert"             # Alert triggered, countdown active
    EMERGENCY = "emergency"     # Emergency services contacted
    COMPLETED = "completed"     # Ride ended normally
    CANCELLED = "cancelled"     # Ride cancelled


class SpeakerRole(str, Enum):
    """Speaker roles in a ride."""

    PASSENGER = "passenger"     # The user (protected person)
    DRIVER = "driver"           # The driver
    UNKNOWN = "unknown"         # Unidentified speaker


class EventType(str, Enum):
    """Pipeline event types."""

    AUDIO_CHUNK = "audio_chunk"
    SPEECH_START = "speech_start"
    SPEECH_END = "speech_end"
    TRANSCRIPT = "transcript"
    SPEAKER_IDENTIFIED = "speaker_identified"
    THREAT_DETECTED = "threat_detected"
    ALERT_TRIGGERED = "alert_triggered"
    PIPELINE_ERROR = "pipeline_error"


class ModelType(str, Enum):
    """ML model types."""

    VAD = "vad"
    ASR = "asr"
    SPEAKER_ENCODER = "speaker_encoder"
    THREAT_CLASSIFIER = "threat_classifier"
    NOISE_REDUCTION = "noise_reduction"


# ===========================================
# Data Classes
# ===========================================

@dataclass
class AudioChunkData:
    """Represents a chunk of audio data."""

    data: bytes
    sample_rate: int = 16000
    channels: int = 1
    format: AudioFormat = AudioFormat.INT16
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    duration_ms: float = 0.0
    ride_id: Optional[str] = None

    def __post_init__(self):
        """Calculate duration if not provided."""
        if self.duration_ms == 0.0 and self.data:
            bytes_per_sample = 2 if self.format == AudioFormat.INT16 else 4
            num_samples = len(self.data) // (bytes_per_sample * self.channels)
            self.duration_ms = (num_samples / self.sample_rate) * 1000

    @property
    def num_samples(self) -> int:
        """Get number of samples in the chunk."""
        bytes_per_sample = 2 if self.format == AudioFormat.INT16 else 4
        return len(self.data) // (bytes_per_sample * self.channels)


@dataclass
class TranscriptSegment:
    """A segment of transcribed speech."""

    text: str
    start_time: float
    end_time: float
    speaker_id: Optional[str] = None
    speaker_role: SpeakerRole = SpeakerRole.UNKNOWN
    confidence: float = 0.0
    language: str = "hi"
    is_final: bool = True
    ride_id: Optional[str] = None

    @property
    def duration(self) -> float:
        """Get segment duration in seconds."""
        return self.end_time - self.start_time


@dataclass
class ThreatAssessment:
    """Threat assessment result."""

    level: ThreatLevel
    score: float  # 0.0 to 1.0
    confidence: float  # 0.0 to 1.0
    categories: list[str] = field(default_factory=list)  # e.g., ["verbal_abuse", "threat"]
    keywords_detected: list[str] = field(default_factory=list)
    transcript: Optional[str] = None
    speaker_id: Optional[str] = None
    speaker_role: SpeakerRole = SpeakerRole.UNKNOWN
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    ride_id: Optional[str] = None

    def should_alert(self, threshold: float = 0.8) -> bool:
        """Check if this assessment should trigger an alert."""
        return self.score >= threshold or self.level in [ThreatLevel.HIGH, ThreatLevel.CRITICAL]


@dataclass
class SpeakerProfile:
    """Speaker voice profile for RVFM."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    role: SpeakerRole = SpeakerRole.UNKNOWN
    embedding: Optional[list[float]] = None  # 192-dim ECAPA-TDNN embedding
    name: Optional[str] = None
    created_at: float = field(default_factory=lambda: datetime.now().timestamp())
    updated_at: float = field(default_factory=lambda: datetime.now().timestamp())
    enrollment_audio_duration: float = 0.0  # Total audio used for enrollment

    @property
    def is_enrolled(self) -> bool:
        """Check if speaker has a valid embedding."""
        return self.embedding is not None and len(self.embedding) > 0


@dataclass
class RideSession:
    """Active ride session."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: RideStatus = RideStatus.PENDING
    passenger_profile: Optional[SpeakerProfile] = None
    driver_profile: Optional[SpeakerProfile] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    threat_history: list[ThreatAssessment] = field(default_factory=list)
    transcript_segments: list[TranscriptSegment] = field(default_factory=list)
    created_at: float = field(default_factory=lambda: datetime.now().timestamp())

    @property
    def duration_seconds(self) -> Optional[float]:
        """Get ride duration in seconds."""
        if self.start_time is None:
            return None
        end = self.end_time or datetime.now().timestamp()
        return end - self.start_time

    @property
    def max_threat_level(self) -> ThreatLevel:
        """Get the maximum threat level during this ride."""
        if not self.threat_history:
            return ThreatLevel.SAFE
        threat_order = [ThreatLevel.SAFE, ThreatLevel.LOW, ThreatLevel.MEDIUM,
                        ThreatLevel.HIGH, ThreatLevel.CRITICAL]
        max_idx = 0
        for assessment in self.threat_history:
            idx = threat_order.index(assessment.level)
            max_idx = max(max_idx, idx)
        return threat_order[max_idx]


@dataclass
class PipelineEvent:
    """Event passed between pipeline stages."""

    event_type: EventType
    data: Any
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    metadata: dict = field(default_factory=dict)
    source_stage: Optional[str] = None
    ride_id: Optional[str] = None

    def with_metadata(self, **kwargs) -> "PipelineEvent":
        """Create a new event with additional metadata."""
        new_metadata = {**self.metadata, **kwargs}
        return PipelineEvent(
            event_type=self.event_type,
            data=self.data,
            timestamp=self.timestamp,
            metadata=new_metadata,
            source_stage=self.source_stage,
            ride_id=self.ride_id,
        )


@dataclass
class ModelInfo:
    """Information about a loaded ML model."""

    name: str
    type: ModelType
    version: str
    device: str  # cuda, cpu
    loaded: bool = False
    load_time_ms: float = 0.0
    memory_mb: float = 0.0
    path: Optional[str] = None


# ===========================================
# Type Aliases
# ===========================================

# Speaker embedding (192-dimensional float vector)
SpeakerEmbedding = list[float]

# Audio samples as numpy-compatible list
AudioSamples = list[float]

# Confidence score (0.0 to 1.0)
Confidence = float

# Timestamp in seconds since epoch
Timestamp = float
