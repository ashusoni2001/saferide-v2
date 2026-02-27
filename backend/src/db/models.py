"""
SafeRide V2 Database Models

SQLAlchemy ORM models for all database entities.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    LargeBinary,
    String,
    Text,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column

from .base import Base
from src.core.types import RideStatus, ThreatLevel, SpeakerRole


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid.uuid4())


class User(Base):
    """User account model."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    email: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    name: Mapped[str] = mapped_column(String(255))
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Google OAuth
    google_id: Mapped[Optional[str]] = mapped_column(
        String(255), unique=True, nullable=True, index=True
    )
    profile_picture_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Settings
    emergency_contacts: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    notification_preferences: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    rides: Mapped[list["Ride"]] = relationship("Ride", back_populates="user")
    speakers: Mapped[list["Speaker"]] = relationship("Speaker", back_populates="user")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email})>"


class RefreshToken(Base):
    """Refresh token for JWT authentication."""

    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    user: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<RefreshToken(id={self.id}, user_id={self.user_id}, revoked={self.revoked})>"


class Speaker(Base):
    """Speaker voice profile for RVFM."""

    __tablename__ = "speakers"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), index=True
    )
    role: Mapped[SpeakerRole] = mapped_column(
        Enum(SpeakerRole), default=SpeakerRole.UNKNOWN
    )
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Voice embedding (192-dim ECAPA-TDNN stored as binary)
    embedding: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    embedding_version: Mapped[str] = mapped_column(String(50), default="ecapa_tdnn_v1")

    # Enrollment metadata
    enrollment_audio_duration: Mapped[float] = mapped_column(Float, default=0.0)
    enrollment_samples_count: Mapped[int] = mapped_column(Integer, default=0)
    is_enrolled: Mapped[bool] = mapped_column(Boolean, default=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="speakers")

    __table_args__ = (
        Index("ix_speakers_user_role", "user_id", "role"),
    )

    def __repr__(self) -> str:
        return f"<Speaker(id={self.id}, role={self.role}, enrolled={self.is_enrolled})>"


class Ride(Base):
    """Ride session model."""

    __tablename__ = "rides"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), index=True
    )
    status: Mapped[RideStatus] = mapped_column(
        Enum(RideStatus), default=RideStatus.PENDING, index=True
    )

    # Speaker profiles used in this ride
    passenger_speaker_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("speakers.id"), nullable=True
    )
    driver_speaker_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("speakers.id"), nullable=True
    )

    # Location data
    start_location: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    end_location: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    current_location: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Timing
    scheduled_start: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    actual_start: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    actual_end: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Threat tracking
    max_threat_level: Mapped[ThreatLevel] = mapped_column(
        Enum(ThreatLevel), default=ThreatLevel.SAFE
    )
    threat_count: Mapped[int] = mapped_column(Integer, default=0)
    alert_triggered: Mapped[bool] = mapped_column(Boolean, default=False)

    # Metadata
    vehicle_info: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    ride_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="rides")
    passenger_speaker: Mapped[Optional["Speaker"]] = relationship(
        "Speaker", foreign_keys=[passenger_speaker_id]
    )
    driver_speaker: Mapped[Optional["Speaker"]] = relationship(
        "Speaker", foreign_keys=[driver_speaker_id]
    )
    alerts: Mapped[list["Alert"]] = relationship("Alert", back_populates="ride")
    transcripts: Mapped[list["TranscriptLog"]] = relationship(
        "TranscriptLog", back_populates="ride"
    )
    threats: Mapped[list["ThreatLog"]] = relationship("ThreatLog", back_populates="ride")

    __table_args__ = (
        Index("ix_rides_user_status", "user_id", "status"),
        Index("ix_rides_user_created", "user_id", "created_at"),
    )

    @property
    def duration_seconds(self) -> Optional[float]:
        """Calculate ride duration in seconds."""
        if not self.actual_start:
            return None
        end = self.actual_end or datetime.utcnow()
        return (end - self.actual_start).total_seconds()

    def __repr__(self) -> str:
        return f"<Ride(id={self.id}, status={self.status})>"


class Alert(Base):
    """Alert record model."""

    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    ride_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("rides.id"), index=True
    )

    # Alert details
    threat_level: Mapped[ThreatLevel] = mapped_column(Enum(ThreatLevel))
    threat_score: Mapped[float] = mapped_column(Float)
    trigger_reason: Mapped[str] = mapped_column(Text)
    categories: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    keywords_detected: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_cancelled: Mapped[bool] = mapped_column(Boolean, default=False)
    cancelled_by_user: Mapped[bool] = mapped_column(Boolean, default=False)
    escalated_to_emergency: Mapped[bool] = mapped_column(Boolean, default=False)

    # Countdown tracking
    countdown_started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    countdown_seconds: Mapped[int] = mapped_column(Integer, default=30)

    # Notification tracking
    notifications_sent: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    emergency_contacts_notified: Mapped[bool] = mapped_column(Boolean, default=False)
    emergency_services_called: Mapped[bool] = mapped_column(Boolean, default=False)

    # Location at time of alert
    location: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Timestamps
    triggered_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Relationships
    ride: Mapped["Ride"] = relationship("Ride", back_populates="alerts")

    def __repr__(self) -> str:
        return f"<Alert(id={self.id}, level={self.threat_level}, active={self.is_active})>"


class TranscriptLog(Base):
    """Transcript segment log."""

    __tablename__ = "transcript_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    ride_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("rides.id"), index=True
    )

    # Transcript data
    text: Mapped[str] = mapped_column(Text)
    speaker_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("speakers.id"), nullable=True
    )
    speaker_role: Mapped[SpeakerRole] = mapped_column(
        Enum(SpeakerRole), default=SpeakerRole.UNKNOWN
    )
    language: Mapped[str] = mapped_column(String(10), default="hi")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)

    # Timing (relative to ride start)
    start_time: Mapped[float] = mapped_column(Float)  # seconds
    end_time: Mapped[float] = mapped_column(Float)  # seconds

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )

    # Relationships
    ride: Mapped["Ride"] = relationship("Ride", back_populates="transcripts")
    speaker: Mapped[Optional["Speaker"]] = relationship("Speaker")

    __table_args__ = (
        Index("ix_transcripts_ride_time", "ride_id", "start_time"),
    )

    def __repr__(self) -> str:
        return f"<TranscriptLog(id={self.id}, text={self.text[:30]}...)>"


class ThreatLog(Base):
    """Threat assessment log."""

    __tablename__ = "threat_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=generate_uuid
    )
    ride_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("rides.id"), index=True
    )

    # Threat assessment
    level: Mapped[ThreatLevel] = mapped_column(Enum(ThreatLevel))
    score: Mapped[float] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float)
    categories: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    keywords_detected: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Related transcript
    transcript_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("transcript_logs.id"), nullable=True
    )
    transcript_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Speaker info
    speaker_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("speakers.id"), nullable=True
    )
    speaker_role: Mapped[SpeakerRole] = mapped_column(
        Enum(SpeakerRole), default=SpeakerRole.UNKNOWN
    )

    # Model info
    model_version: Mapped[str] = mapped_column(String(50), default="hingbert_v1")

    # Timestamps
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )

    # Relationships
    ride: Mapped["Ride"] = relationship("Ride", back_populates="threats")
    transcript: Mapped[Optional["TranscriptLog"]] = relationship("TranscriptLog")
    speaker: Mapped[Optional["Speaker"]] = relationship("Speaker")

    __table_args__ = (
        Index("ix_threats_ride_level", "ride_id", "level"),
    )

    def __repr__(self) -> str:
        return f"<ThreatLog(id={self.id}, level={self.level}, score={self.score})>"
