"""
Speaker Service

Business logic for speaker profile management and RVFM.
"""

import struct
from typing import Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from src.core import get_logger
from src.core.types import SpeakerRole
from src.core.exceptions import (
    SpeakerError,
    SpeakerNotEnrolledError,
    SpeakerEnrollmentError,
)
from src.db.models import Speaker
from .base import BaseService

logger = get_logger(__name__)


class SpeakerService(BaseService[Speaker]):
    """Service for managing speaker profiles."""

    # Expected embedding dimension for ECAPA-TDNN
    EMBEDDING_DIM = 192

    def __init__(self, db: AsyncSession):
        super().__init__(db, Speaker)

    async def create_speaker(
        self,
        user_id: str,
        role: SpeakerRole,
        name: Optional[str] = None,
    ) -> Speaker:
        """
        Create a new speaker profile.

        Args:
            user_id: User ID who owns this speaker profile
            role: Speaker role (passenger, driver, unknown)
            name: Optional display name

        Returns:
            Created speaker instance
        """
        speaker = await self.create(
            user_id=user_id,
            role=role,
            name=name,
        )

        logger.info(
            f"Speaker profile created",
            extra={
                "speaker_id": speaker.id,
                "user_id": user_id,
                "role": role.value,
            },
        )

        return speaker

    async def enroll_speaker(
        self,
        speaker_id: str,
        embedding: list[float],
        audio_duration: float,
    ) -> Speaker:
        """
        Enroll a speaker with their voice embedding.

        Args:
            speaker_id: Speaker profile ID
            embedding: Voice embedding (192-dim float vector)
            audio_duration: Duration of audio used for enrollment (seconds)

        Returns:
            Updated speaker instance

        Raises:
            SpeakerEnrollmentError: If enrollment fails
        """
        speaker = await self.get_by_id(speaker_id)
        if not speaker:
            raise SpeakerError(f"Speaker profile not found: {speaker_id}")

        # Validate embedding dimension
        if len(embedding) != self.EMBEDDING_DIM:
            raise SpeakerEnrollmentError(
                reason=f"Invalid embedding dimension: {len(embedding)}, expected {self.EMBEDDING_DIM}",
                speaker_id=speaker_id,
            )

        # Validate minimum audio duration (3 seconds recommended)
        if audio_duration < 2.0:
            raise SpeakerEnrollmentError(
                reason=f"Insufficient audio duration: {audio_duration:.1f}s, minimum 2s required",
                speaker_id=speaker_id,
            )

        # Convert embedding to bytes for storage
        embedding_bytes = self._embedding_to_bytes(embedding)

        # Update or average with existing embedding
        if speaker.is_enrolled and speaker.embedding:
            # Average with existing embedding for improved accuracy
            existing = self._bytes_to_embedding(speaker.embedding)
            averaged = self._average_embeddings(existing, embedding)
            embedding_bytes = self._embedding_to_bytes(averaged)
            speaker.enrollment_samples_count += 1
        else:
            speaker.enrollment_samples_count = 1

        speaker.embedding = embedding_bytes
        speaker.enrollment_audio_duration += audio_duration
        speaker.is_enrolled = True

        await self.db.flush()
        await self.db.refresh(speaker)

        logger.info(
            f"Speaker enrolled successfully",
            extra={
                "speaker_id": speaker_id,
                "audio_duration": audio_duration,
                "total_samples": speaker.enrollment_samples_count,
            },
        )

        return speaker

    async def get_embedding(self, speaker_id: str) -> list[float]:
        """
        Get the voice embedding for a speaker.

        Args:
            speaker_id: Speaker profile ID

        Returns:
            192-dim voice embedding

        Raises:
            SpeakerNotEnrolledError: If speaker is not enrolled
        """
        speaker = await self.get_by_id(speaker_id)
        if not speaker:
            raise SpeakerError(f"Speaker profile not found: {speaker_id}")

        if not speaker.is_enrolled or not speaker.embedding:
            raise SpeakerNotEnrolledError(speaker_id)

        return self._bytes_to_embedding(speaker.embedding)

    async def get_user_speakers(
        self,
        user_id: str,
        role: Optional[SpeakerRole] = None,
    ) -> list[Speaker]:
        """
        Get speaker profiles for a user.

        Args:
            user_id: User ID
            role: Optional filter by role

        Returns:
            List of speaker profiles
        """
        query = select(Speaker).where(Speaker.user_id == user_id)

        if role:
            query = query.where(Speaker.role == role)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_enrolled_speakers(self, user_id: str) -> list[Speaker]:
        """
        Get enrolled speaker profiles for a user.

        Args:
            user_id: User ID

        Returns:
            List of enrolled speaker profiles
        """
        result = await self.db.execute(
            select(Speaker).where(
                and_(
                    Speaker.user_id == user_id,
                    Speaker.is_enrolled == True,
                )
            )
        )
        return list(result.scalars().all())

    async def match_speaker(
        self,
        user_id: str,
        embedding: list[float],
        threshold: float = 0.75,
    ) -> tuple[Optional[Speaker], float]:
        """
        Match an embedding against enrolled speakers for a user.

        This is the core RVFM matching function.

        Args:
            user_id: User ID to search within
            embedding: Voice embedding to match
            threshold: Minimum similarity threshold

        Returns:
            Tuple of (matched_speaker, similarity_score)
            Returns (None, 0.0) if no match above threshold
        """
        enrolled_speakers = await self.get_enrolled_speakers(user_id)

        if not enrolled_speakers:
            return None, 0.0

        best_match: Optional[Speaker] = None
        best_score = 0.0

        for speaker in enrolled_speakers:
            stored_embedding = self._bytes_to_embedding(speaker.embedding)
            similarity = self._cosine_similarity(embedding, stored_embedding)

            if similarity > best_score:
                best_score = similarity
                best_match = speaker

        if best_score >= threshold:
            logger.debug(
                f"Speaker matched",
                extra={
                    "speaker_id": best_match.id if best_match else None,
                    "role": best_match.role.value if best_match else None,
                    "similarity": best_score,
                },
            )
            return best_match, best_score

        return None, best_score

    async def clear_enrollment(self, speaker_id: str) -> Speaker:
        """
        Clear enrollment data for a speaker (re-enrollment).

        Args:
            speaker_id: Speaker profile ID

        Returns:
            Updated speaker instance
        """
        speaker = await self.get_by_id(speaker_id)
        if not speaker:
            raise SpeakerError(f"Speaker profile not found: {speaker_id}")

        speaker.embedding = None
        speaker.is_enrolled = False
        speaker.enrollment_audio_duration = 0.0
        speaker.enrollment_samples_count = 0

        await self.db.flush()
        await self.db.refresh(speaker)

        logger.info(
            f"Speaker enrollment cleared",
            extra={"speaker_id": speaker_id},
        )

        return speaker

    # ===========================================
    # Helper Methods
    # ===========================================

    def _embedding_to_bytes(self, embedding: list[float]) -> bytes:
        """Convert embedding list to bytes for storage."""
        return struct.pack(f'{len(embedding)}f', *embedding)

    def _bytes_to_embedding(self, data: bytes) -> list[float]:
        """Convert stored bytes back to embedding list."""
        num_floats = len(data) // 4  # 4 bytes per float
        return list(struct.unpack(f'{num_floats}f', data))

    def _cosine_similarity(self, a: list[float], b: list[float]) -> float:
        """
        Calculate cosine similarity between two embeddings.

        Args:
            a: First embedding
            b: Second embedding

        Returns:
            Cosine similarity (0.0 to 1.0)
        """
        import math

        dot_product = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        raw = dot_product / (norm_a * norm_b)
        # Normalize from [-1, 1] to [0, 1] to match ECAPASpeakerEncoder.compute_similarity()
        return (raw + 1.0) / 2.0

    def _average_embeddings(
        self,
        existing: list[float],
        new: list[float],
    ) -> list[float]:
        """
        Average two embeddings for improved enrollment.

        Uses weighted average giving more weight to existing embedding.
        """
        weight = 0.7  # Weight for existing embedding
        return [
            weight * e + (1 - weight) * n
            for e, n in zip(existing, new)
        ]
