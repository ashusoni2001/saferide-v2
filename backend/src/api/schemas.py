"""
API Schemas

Pydantic models for request/response validation.
"""

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict

from src.core.types import RideStatus, ThreatLevel, SpeakerRole


# ===========================================
# Base Schemas
# ===========================================

class BaseResponse(BaseModel):
    """Base response with common fields."""

    model_config = ConfigDict(from_attributes=True)


# ===========================================
# Ride Schemas
# ===========================================

class LocationSchema(BaseModel):
    """Location data schema."""

    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy: Optional[float] = None
    altitude: Optional[float] = None
    address: Optional[str] = None


class VehicleInfoSchema(BaseModel):
    """Vehicle information schema."""

    license_plate: Optional[str] = None
    model: Optional[str] = None
    color: Optional[str] = None
    driver_name: Optional[str] = None
    driver_phone: Optional[str] = None


class RideCreateRequest(BaseModel):
    """Request to create a new ride."""

    vehicle_info: Optional[VehicleInfoSchema] = None
    start_location: Optional[LocationSchema] = None
    scheduled_start: Optional[datetime] = None


class RideUpdateRequest(BaseModel):
    """Request to update a ride."""

    status: Optional[RideStatus] = None
    current_location: Optional[LocationSchema] = None
    end_location: Optional[LocationSchema] = None
    vehicle_info: Optional[VehicleInfoSchema] = None


class RideResponse(BaseResponse):
    """Ride response schema."""

    id: str
    user_id: str
    status: RideStatus
    passenger_speaker_id: Optional[str] = None
    driver_speaker_id: Optional[str] = None
    start_location: Optional[dict] = None
    end_location: Optional[dict] = None
    current_location: Optional[dict] = None
    scheduled_start: Optional[datetime] = None
    actual_start: Optional[datetime] = None
    actual_end: Optional[datetime] = None
    max_threat_level: ThreatLevel
    threat_count: int
    alert_triggered: bool
    vehicle_info: Optional[dict] = None
    created_at: datetime
    updated_at: datetime
    duration_seconds: Optional[float] = None


class RideListResponse(BaseModel):
    """Response for ride list."""

    rides: list[RideResponse]
    total: int
    skip: int
    limit: int


# ===========================================
# Speaker/Enrollment Schemas
# ===========================================

class SpeakerCreateRequest(BaseModel):
    """Request to create a speaker profile."""

    role: SpeakerRole
    name: Optional[str] = None


class SpeakerEnrollRequest(BaseModel):
    """Request to enroll speaker with audio."""

    audio_base64: str = Field(..., description="Base64 encoded audio (16-bit PCM, 16kHz)")
    audio_duration: float = Field(..., gt=0, description="Audio duration in seconds")
    sample_rate: int = Field(default=16000, description="Audio sample rate")


class SpeakerResponse(BaseResponse):
    """Speaker profile response."""

    id: str
    user_id: str
    role: SpeakerRole
    name: Optional[str] = None
    is_enrolled: bool
    enrollment_audio_duration: float
    enrollment_samples_count: int
    created_at: datetime
    updated_at: datetime


class SpeakerListResponse(BaseModel):
    """Response for speaker list."""

    speakers: list[SpeakerResponse]


class EnrollmentStatusResponse(BaseModel):
    """Enrollment status response."""

    speaker_id: str
    is_enrolled: bool
    enrollment_audio_duration: float
    enrollment_samples_count: int
    ready_for_matching: bool


# ===========================================
# Emergency Contact Schemas
# ===========================================

class EmergencyContact(BaseModel):
    """A single emergency contact."""

    name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., pattern=r"^\+?[1-9]\d{6,14}$")
    relationship: str = Field(default="other", max_length=50)


class EmergencyContactsRequest(BaseModel):
    """Request to set emergency contacts."""

    contacts: list[EmergencyContact] = Field(..., max_length=5)


class EmergencyContactsResponse(BaseModel):
    """Response with emergency contacts."""

    contacts: list[EmergencyContact]
    updated_at: datetime


# ===========================================
# Alert Schemas
# ===========================================

class AlertTriggerRequest(BaseModel):
    """Request to manually trigger an alert."""

    reason: str = Field(..., min_length=1, max_length=500)
    threat_level: ThreatLevel = ThreatLevel.HIGH
    location: Optional[LocationSchema] = None


class AlertCancelRequest(BaseModel):
    """Request to cancel an alert."""

    reason: Optional[str] = Field(None, max_length=500, description="Reason for cancellation")
    cancel_code: Optional[str] = Field(None, description="Optional safety cancel code")


class AlertResponse(BaseResponse):
    """Alert response schema."""

    id: str
    ride_id: str
    threat_level: ThreatLevel
    threat_score: float
    trigger_reason: str
    categories: Optional[list[str]] = None
    keywords_detected: Optional[list[str]] = None
    is_active: bool
    is_cancelled: bool
    cancelled_by_user: bool
    escalated_to_emergency: bool
    countdown_started_at: Optional[datetime] = None
    countdown_seconds: int
    location: Optional[dict] = None
    triggered_at: datetime
    resolved_at: Optional[datetime] = None


class AlertListResponse(BaseModel):
    """Response for alert list."""

    alerts: list[AlertResponse]
    total: int


# ===========================================
# Transcript Schemas
# ===========================================

class TranscriptResponse(BaseResponse):
    """Transcript segment response."""

    id: str
    ride_id: str
    text: str
    speaker_id: Optional[str] = None
    speaker_role: SpeakerRole
    language: str
    confidence: float
    start_time: float
    end_time: float
    created_at: datetime


class TranscriptListResponse(BaseModel):
    """Response for transcript list."""

    transcripts: list[TranscriptResponse]
    total: int


# ===========================================
# WebSocket Schemas
# ===========================================

class WSMessage(BaseModel):
    """WebSocket message base."""

    type: str
    timestamp: float = Field(default_factory=lambda: datetime.now().timestamp())


class WSAudioChunk(WSMessage):
    """WebSocket audio chunk message."""

    type: str = "audio_chunk"
    audio_base64: str
    sequence: int
    sample_rate: int = 16000


class WSTranscript(WSMessage):
    """WebSocket transcript message."""

    type: str = "transcript"
    text: str
    speaker_id: Optional[str] = None
    speaker_role: SpeakerRole = SpeakerRole.UNKNOWN
    confidence: float
    start_time: float
    end_time: float
    is_final: bool = True


class WSThreatAlert(WSMessage):
    """WebSocket threat alert message."""

    type: str = "threat_alert"
    level: ThreatLevel
    score: float
    confidence: float
    categories: list[str]
    transcript: Optional[str] = None
    countdown_seconds: int = 30


class WSError(WSMessage):
    """WebSocket error message."""

    type: str = "error"
    error: str
    code: str


class WSConnectionStatus(WSMessage):
    """WebSocket connection status message."""

    type: str = "connection_status"
    status: str  # connected, disconnected, reconnecting
    ride_id: Optional[str] = None


# ===========================================
# Pipeline Status Schemas
# ===========================================

class PipelineStatusResponse(BaseModel):
    """Pipeline status response."""

    running: bool
    noise_reduction_enabled: bool
    metrics: dict[str, Any]
    stages: dict[str, dict[str, Any]]
    started_at: Optional[str] = None
    last_event_at: Optional[str] = None


# ===========================================
# Error Schemas
# ===========================================

class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    message: str
    details: Optional[dict] = None
