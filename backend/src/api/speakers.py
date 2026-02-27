"""
Speakers API Router

REST endpoints for speaker enrollment and management.

Implements:
- P4-011: POST /api/v1/rides/{id}/enroll
- P4-012: GET /api/v1/rides/{id}/speakers
- P4-013: Handle audio upload (base64/multipart)
"""

import base64
from typing import Optional

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger, settings
from src.core.types import SpeakerRole
from src.core.exceptions import SpeakerEnrollmentError, SpeakerError
from src.services.ride_service import RideService
from src.services.speaker_service import SpeakerService
from .deps import get_db, get_current_user_id, get_ride_service, get_speaker_service
from .schemas import (
    SpeakerCreateRequest,
    SpeakerEnrollRequest,
    SpeakerResponse,
    SpeakerListResponse,
    EnrollmentStatusResponse,
)

logger = get_logger(__name__)

router = APIRouter()


def _speaker_to_response(speaker) -> SpeakerResponse:
    """Convert speaker model to response schema."""
    return SpeakerResponse(
        id=speaker.id,
        user_id=speaker.user_id,
        role=speaker.role,
        name=speaker.name,
        is_enrolled=speaker.is_enrolled,
        enrollment_audio_duration=speaker.enrollment_audio_duration,
        enrollment_samples_count=speaker.enrollment_samples_count,
        created_at=speaker.created_at,
        updated_at=speaker.updated_at,
    )


@router.post(
    "",
    response_model=SpeakerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create speaker profile",
    description="Create a new speaker profile for voice enrollment.",
)
async def create_speaker(
    request: SpeakerCreateRequest,
    user_id: str = Depends(get_current_user_id),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    Create a new speaker profile.

    - Role must be PASSENGER or DRIVER
    - Profile starts un-enrolled (no voice embedding)
    """
    speaker = await speaker_service.create_speaker(
        user_id=user_id,
        role=request.role,
        name=request.name,
    )

    await speaker_service.db.commit()

    logger.info(
        f"Speaker profile created via API",
        extra={"speaker_id": speaker.id, "role": request.role.value},
    )

    return _speaker_to_response(speaker)


@router.get(
    "",
    response_model=SpeakerListResponse,
    summary="List user speakers",
    description="Get all speaker profiles for the current user.",
)
async def list_speakers(
    role: Optional[SpeakerRole] = None,
    user_id: str = Depends(get_current_user_id),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    List user's speaker profiles.

    - Can filter by role (passenger/driver)
    """
    speakers = await speaker_service.get_user_speakers(user_id, role=role)

    return SpeakerListResponse(
        speakers=[_speaker_to_response(s) for s in speakers],
    )


@router.get(
    "/me/enrolled",
    response_model=Optional[SpeakerResponse],
    summary="Get enrolled passenger profile",
    description="Get the current user's enrolled passenger speaker profile, if any.",
)
async def get_enrolled_passenger(
    user_id: str = Depends(get_current_user_id),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    Get the user's enrolled passenger speaker profile.

    Returns the first enrolled PASSENGER profile, or null if none.
    Mobile uses this to check enrollment status and avoid creating duplicates.
    """
    speakers = await speaker_service.get_user_speakers(user_id, role=SpeakerRole.PASSENGER)

    for speaker in speakers:
        if speaker.is_enrolled:
            return _speaker_to_response(speaker)

    return None


@router.get(
    "/{speaker_id}",
    response_model=SpeakerResponse,
    summary="Get speaker profile",
    description="Get details of a specific speaker profile.",
)
async def get_speaker(
    speaker_id: str,
    user_id: str = Depends(get_current_user_id),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    Get a speaker profile by ID.
    """
    speaker = await speaker_service.get_by_id(speaker_id)

    if not speaker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Speaker not found: {speaker_id}",
        )

    if speaker.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this speaker",
        )

    return _speaker_to_response(speaker)


@router.post(
    "/{speaker_id}/enroll",
    response_model=EnrollmentStatusResponse,
    summary="Enroll speaker with audio",
    description="Submit audio sample for speaker enrollment. Audio should be 3-5 seconds of clear speech.",
)
async def enroll_speaker(
    speaker_id: str,
    request: SpeakerEnrollRequest,
    user_id: str = Depends(get_current_user_id),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    Enroll a speaker with voice audio.

    - Decodes base64 audio
    - Extracts voice embedding using ECAPA-TDNN
    - Stores embedding for future matching
    """
    speaker = await speaker_service.get_by_id(speaker_id)

    if not speaker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Speaker not found: {speaker_id}",
        )

    if speaker.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to enroll this speaker",
        )

    try:
        # Decode base64 audio
        try:
            audio_bytes = base64.b64decode(request.audio_base64)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid base64 audio data",
            )

        # Convert to numpy array (assuming 16-bit PCM)
        audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32)
        audio_np = audio_np / 32768.0  # Normalize to [-1, 1]

        # Validate audio duration
        expected_samples = int(request.audio_duration * request.sample_rate)
        if abs(len(audio_np) - expected_samples) > request.sample_rate * 0.5:
            # Allow 0.5 second tolerance
            logger.warning(
                f"Audio duration mismatch",
                extra={
                    "expected_samples": expected_samples,
                    "actual_samples": len(audio_np),
                },
            )

        # Extract embedding using ECAPA-TDNN
        # This will be lazy-loaded from the models
        embedding = await _extract_embedding(audio_np, request.sample_rate)

        # Enroll speaker
        speaker = await speaker_service.enroll_speaker(
            speaker_id=speaker_id,
            embedding=embedding,
            audio_duration=request.audio_duration,
        )

        await speaker_service.db.commit()

        logger.info(
            f"Speaker enrolled via API",
            extra={
                "speaker_id": speaker_id,
                "audio_duration": request.audio_duration,
                "total_samples": speaker.enrollment_samples_count,
            },
        )

        return EnrollmentStatusResponse(
            speaker_id=speaker.id,
            is_enrolled=speaker.is_enrolled,
            enrollment_audio_duration=speaker.enrollment_audio_duration,
            enrollment_samples_count=speaker.enrollment_samples_count,
            ready_for_matching=speaker.enrollment_audio_duration >= 3.0,
        )

    except SpeakerEnrollmentError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{speaker_id}/enroll/audio",
    response_model=EnrollmentStatusResponse,
    summary="Enroll speaker with audio file",
    description="Upload audio file for speaker enrollment. Supports WAV format.",
)
async def enroll_speaker_multipart(
    speaker_id: str,
    audio_file: UploadFile = File(..., description="Audio file (WAV, 16kHz, mono)"),
    user_id: str = Depends(get_current_user_id),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    Enroll a speaker with uploaded audio file.

    Supports multipart file upload for larger audio samples.
    """
    speaker = await speaker_service.get_by_id(speaker_id)

    if not speaker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Speaker not found: {speaker_id}",
        )

    if speaker.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to enroll this speaker",
        )

    try:
        # Read audio file
        audio_bytes = await audio_file.read()

        # Parse WAV or raw PCM
        audio_np, sample_rate = _parse_audio_file(audio_bytes, audio_file.filename)

        # Calculate duration
        audio_duration = len(audio_np) / sample_rate

        # Validate minimum duration
        if audio_duration < 2.0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Audio too short: {audio_duration:.1f}s, minimum 2s required",
            )

        # Resample if needed
        if sample_rate != 16000:
            audio_np = _resample_audio(audio_np, sample_rate, 16000)

        # Extract embedding
        embedding = await _extract_embedding(audio_np, 16000)

        # Enroll speaker
        speaker = await speaker_service.enroll_speaker(
            speaker_id=speaker_id,
            embedding=embedding,
            audio_duration=audio_duration,
        )

        await speaker_service.db.commit()

        logger.info(
            f"Speaker enrolled via multipart upload",
            extra={
                "speaker_id": speaker_id,
                "filename": audio_file.filename,
                "audio_duration": audio_duration,
            },
        )

        return EnrollmentStatusResponse(
            speaker_id=speaker.id,
            is_enrolled=speaker.is_enrolled,
            enrollment_audio_duration=speaker.enrollment_audio_duration,
            enrollment_samples_count=speaker.enrollment_samples_count,
            ready_for_matching=speaker.enrollment_audio_duration >= 3.0,
        )

    except SpeakerEnrollmentError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.delete(
    "/{speaker_id}/enrollment",
    response_model=SpeakerResponse,
    summary="Clear enrollment",
    description="Clear speaker enrollment data. Requires re-enrollment.",
)
async def clear_enrollment(
    speaker_id: str,
    user_id: str = Depends(get_current_user_id),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    Clear speaker enrollment.

    - Removes voice embedding
    - Resets enrollment metadata
    - Speaker must re-enroll to use matching
    """
    speaker = await speaker_service.get_by_id(speaker_id)

    if not speaker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Speaker not found: {speaker_id}",
        )

    if speaker.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this speaker",
        )

    speaker = await speaker_service.clear_enrollment(speaker_id)
    await speaker_service.db.commit()

    logger.info(f"Speaker enrollment cleared via API", extra={"speaker_id": speaker_id})

    return _speaker_to_response(speaker)


@router.delete(
    "/{speaker_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete speaker profile",
    description="Permanently delete a speaker profile.",
)
async def delete_speaker(
    speaker_id: str,
    user_id: str = Depends(get_current_user_id),
    speaker_service: SpeakerService = Depends(get_speaker_service),
):
    """
    Delete a speaker profile.

    - Permanently removes profile and enrollment data
    """
    speaker = await speaker_service.get_by_id(speaker_id)

    if not speaker:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Speaker not found: {speaker_id}",
        )

    if speaker.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this speaker",
        )

    await speaker_service.delete(speaker_id)
    await speaker_service.db.commit()

    logger.info(f"Speaker profile deleted via API", extra={"speaker_id": speaker_id})


# ===========================================
# Helper Functions
# ===========================================

# Global speaker encoder instance (lazy loaded, or shared from pipeline)
_speaker_encoder = None


def set_shared_speaker_encoder(encoder) -> None:
    """Share an already-loaded ECAPA encoder from the pipeline.

    Called by the app startup after pipeline initialization to avoid
    loading a duplicate model (~100MB VRAM/RAM).
    """
    global _speaker_encoder
    _speaker_encoder = encoder
    logger.info("Speakers API: using shared ECAPA encoder from pipeline")


async def _get_speaker_encoder():
    """Get or create speaker encoder instance."""
    global _speaker_encoder

    if _speaker_encoder is None:
        from src.models import ECAPASpeakerEncoder

        _speaker_encoder = ECAPASpeakerEncoder(device=settings.whisper_device)
        await _speaker_encoder.load()

    return _speaker_encoder


async def _extract_embedding(audio: np.ndarray, sample_rate: int) -> list[float]:
    """
    Extract voice embedding from audio.

    Args:
        audio: Audio samples as numpy array
        sample_rate: Audio sample rate

    Returns:
        192-dim voice embedding as list
    """
    encoder = await _get_speaker_encoder()

    # Extract embedding
    embedding_np = await encoder.extract_embedding(audio, sample_rate=sample_rate)

    return embedding_np.tolist()


def _parse_audio_file(audio_bytes: bytes, filename: Optional[str]) -> tuple[np.ndarray, int]:
    """
    Parse audio file to numpy array.

    Args:
        audio_bytes: Raw file bytes
        filename: Original filename (for format detection)

    Returns:
        Tuple of (audio_samples, sample_rate)
    """
    import io
    import wave

    # Try WAV format
    if filename and filename.lower().endswith('.wav'):
        try:
            with wave.open(io.BytesIO(audio_bytes), 'rb') as wav:
                sample_rate = wav.getframerate()
                n_channels = wav.getnchannels()
                sample_width = wav.getsampwidth()
                frames = wav.readframes(wav.getnframes())

                # Convert to numpy
                if sample_width == 2:
                    audio_np = np.frombuffer(frames, dtype=np.int16)
                elif sample_width == 4:
                    audio_np = np.frombuffer(frames, dtype=np.int32)
                else:
                    raise ValueError(f"Unsupported sample width: {sample_width}")

                # Convert to float
                audio_np = audio_np.astype(np.float32)
                if sample_width == 2:
                    audio_np = audio_np / 32768.0
                elif sample_width == 4:
                    audio_np = audio_np / 2147483648.0

                # Convert stereo to mono
                if n_channels == 2:
                    audio_np = audio_np.reshape(-1, 2).mean(axis=1)

                return audio_np, sample_rate

        except Exception as e:
            logger.warning(f"Failed to parse WAV: {e}")

    # Assume raw 16-bit PCM at 16kHz
    audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32)
    audio_np = audio_np / 32768.0

    return audio_np, 16000


def _resample_audio(audio: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    """
    Resample audio to target sample rate.

    Uses simple linear interpolation for efficiency.
    For better quality, scipy or librosa could be used.
    """
    if orig_sr == target_sr:
        return audio

    # Simple resampling using linear interpolation
    duration = len(audio) / orig_sr
    target_length = int(duration * target_sr)

    # Create time indices
    orig_times = np.linspace(0, duration, len(audio))
    target_times = np.linspace(0, duration, target_length)

    # Interpolate
    resampled = np.interp(target_times, orig_times, audio)

    return resampled.astype(np.float32)
