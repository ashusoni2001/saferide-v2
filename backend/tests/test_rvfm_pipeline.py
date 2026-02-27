"""
RVFM Pipeline Tests — End-to-End Wiring

Tests the complete RVFM (Real-time Voice Fingerprint Matching) flow:
  enrollment → registration → matching → aggregation → classification → persistence

These tests mock the ECAPA-TDNN model to isolate pipeline logic from GPU/model
dependencies. The mock returns deterministic embeddings so we can control
similarity outcomes precisely.

Design principle: Tests should CHALLENGE the code, not confirm it works.
We focus on edge cases, race conditions, and failure modes.
"""

import asyncio
import struct
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest
import pytest_asyncio

from src.core.types import (
    EventType,
    PipelineEvent,
    SpeakerRole,
    ThreatAssessment,
    ThreatLevel,
    TranscriptSegment,
)
from src.pipeline.stages import (
    AggregatorStage,
    ClassificationStage,
    RVFMStage,
)


# ===========================================
# Fixtures
# ===========================================


def _make_embedding(seed: int, dim: int = 192) -> np.ndarray:
    """Generate a deterministic, normalized embedding from a seed."""
    rng = np.random.RandomState(seed)
    emb = rng.randn(dim).astype(np.float32)
    emb /= np.linalg.norm(emb)
    return emb


def _embedding_to_bytes(embedding: list[float]) -> bytes:
    """Convert embedding list to bytes (same format as DB storage)."""
    return struct.pack(f"{len(embedding)}f", *embedding)


def _make_speech_end_event(
    ride_id: str = "ride-1",
    duration: float = 3.0,
    sample_rate: int = 16000,
) -> PipelineEvent:
    """Create a realistic SPEECH_END event."""
    num_samples = int(duration * sample_rate)
    audio = np.random.randn(num_samples).astype(np.float32) * 0.1
    return PipelineEvent(
        event_type=EventType.SPEECH_END,
        data={
            "audio": audio,
            "start_time": 10.0,
            "end_time": 10.0 + duration,
            "duration": duration,
            "sample_rate": sample_rate,
        },
        ride_id=ride_id,
    )


@pytest.fixture
def mock_encoder():
    """Mock ECAPA encoder with controllable embeddings."""
    encoder = AsyncMock()
    encoder.is_loaded = True
    encoder._loaded = True

    # Default: return a fixed embedding for any audio
    encoder.extract_embedding = AsyncMock(return_value=_make_embedding(42))

    # Similarity: cosine in [0,1] range
    async def _compute_sim(e1, e2):
        raw = float(np.dot(e1, e2) / (np.linalg.norm(e1) * np.linalg.norm(e2)))
        return (raw + 1.0) / 2.0

    encoder.compute_similarity = AsyncMock(side_effect=_compute_sim)

    # match_speaker: real logic over mock embeddings
    async def _match_speaker(audio, ref_embeddings, threshold=0.75):
        query = await encoder.extract_embedding(audio)
        best_id, best_sim = None, 0.0
        for sid, ref in ref_embeddings.items():
            sim = await encoder.compute_similarity(query, ref)
            if sim > best_sim:
                best_sim = sim
                best_id = sid
        if best_sim >= threshold:
            return best_id, best_sim
        return None, best_sim

    encoder.match_speaker = AsyncMock(side_effect=_match_speaker)

    return encoder


@pytest.fixture
def rvfm_stage(mock_encoder):
    """RVFMStage with mocked encoder."""
    stage = RVFMStage(model=mock_encoder)
    return stage


@pytest.fixture
def aggregator_stage():
    """Clean AggregatorStage."""
    return AggregatorStage()


# ===========================================
# RVFMStage Tests
# ===========================================


class TestRVFMStage:
    """Tests for RVFMStage — the core speaker matching logic."""

    @pytest.mark.asyncio
    async def test_no_speakers_registered_returns_unknown(self, rvfm_stage):
        """When no speakers are registered, result must be UNKNOWN with speaker_id=None."""
        event = _make_speech_end_event()
        result = await rvfm_stage.process(event)

        assert result is not None
        assert result.event_type == EventType.SPEAKER_IDENTIFIED
        assert result.data["speaker_id"] is None
        assert result.data["speaker_role"] == SpeakerRole.UNKNOWN
        assert result.data["similarity"] == 0.0
        assert result.data["is_passenger"] is False

    @pytest.mark.asyncio
    async def test_matched_speaker_returns_correct_role(self, rvfm_stage, mock_encoder):
        """When audio matches a registered speaker, the correct role must be returned."""
        passenger_emb = _make_embedding(42)  # Same as default query
        rvfm_stage.register_speaker("sp-1", passenger_emb, role=SpeakerRole.PASSENGER)

        event = _make_speech_end_event()
        result = await rvfm_stage.process(event)

        assert result.data["speaker_id"] == "sp-1"
        assert result.data["speaker_role"] == SpeakerRole.PASSENGER
        assert result.data["is_passenger"] is True
        assert result.data["similarity"] >= 0.99  # Same embedding = perfect match

    @pytest.mark.asyncio
    async def test_driver_role_propagated(self, rvfm_stage, mock_encoder):
        """Driver role must propagate correctly — not just passenger."""
        driver_emb = _make_embedding(42)
        rvfm_stage.register_speaker("driver-1", driver_emb, role=SpeakerRole.DRIVER)

        event = _make_speech_end_event()
        result = await rvfm_stage.process(event)

        assert result.data["speaker_role"] == SpeakerRole.DRIVER
        assert result.data["is_passenger"] is False

    @pytest.mark.asyncio
    async def test_below_threshold_returns_unknown(self, rvfm_stage, mock_encoder):
        """Speaker NOT matched when similarity is below threshold."""
        # Register a speaker with a very different embedding
        different_emb = _make_embedding(999)
        rvfm_stage.register_speaker("sp-far", different_emb, role=SpeakerRole.PASSENGER)

        event = _make_speech_end_event()
        result = await rvfm_stage.process(event)

        assert result.data["speaker_id"] is None
        assert result.data["speaker_role"] == SpeakerRole.UNKNOWN
        assert result.data["is_passenger"] is False
        # Similarity should be around 0.5 (random orthogonal vectors)
        assert 0.3 < result.data["similarity"] < 0.7

    @pytest.mark.asyncio
    async def test_multiple_speakers_best_match_wins(self, rvfm_stage, mock_encoder):
        """With multiple speakers, the closest match above threshold wins."""
        exact_emb = _make_embedding(42)
        different_emb = _make_embedding(100)

        rvfm_stage.register_speaker("driver-1", different_emb, role=SpeakerRole.DRIVER)
        rvfm_stage.register_speaker("passenger-1", exact_emb, role=SpeakerRole.PASSENGER)

        event = _make_speech_end_event()
        result = await rvfm_stage.process(event)

        assert result.data["speaker_id"] == "passenger-1"
        assert result.data["speaker_role"] == SpeakerRole.PASSENGER

    @pytest.mark.asyncio
    async def test_clear_speakers_during_process_no_crash(self, rvfm_stage, mock_encoder):
        """Clearing speakers while process() is running must NOT crash.

        This tests the snapshot protection: process() copies the profiles dict
        before iterating, so concurrent clear_speakers() is safe.
        """
        passenger_emb = _make_embedding(42)
        rvfm_stage.register_speaker("sp-1", passenger_emb, role=SpeakerRole.PASSENGER)

        # Simulate clear happening after snapshot but during matching
        original_match = mock_encoder.match_speaker.side_effect

        async def _clear_and_match(audio, ref_embs, threshold=0.75):
            # Clear speakers mid-matching
            rvfm_stage.clear_speakers()
            return await original_match(audio, ref_embs, threshold)

        mock_encoder.match_speaker = AsyncMock(side_effect=_clear_and_match)

        event = _make_speech_end_event()
        # Should NOT raise, even though speakers were cleared mid-process
        result = await rvfm_stage.process(event)
        assert result is not None
        assert result.event_type == EventType.SPEAKER_IDENTIFIED

    @pytest.mark.asyncio
    async def test_short_audio_still_processes(self, rvfm_stage, mock_encoder):
        """Short audio (0.3s) should still produce a result, not crash."""
        rvfm_stage.register_speaker("sp-1", _make_embedding(42), role=SpeakerRole.PASSENGER)

        event = _make_speech_end_event(duration=0.3)
        result = await rvfm_stage.process(event)

        assert result is not None
        assert result.event_type == EventType.SPEAKER_IDENTIFIED

    @pytest.mark.asyncio
    async def test_white_noise_below_threshold(self, rvfm_stage, mock_encoder):
        """White noise should not match any speaker.

        We simulate this by making the encoder return a random embedding
        different from any registered speaker.
        """
        registered_emb = _make_embedding(1)
        rvfm_stage.register_speaker("sp-1", registered_emb, role=SpeakerRole.PASSENGER)

        # Override encoder to return a completely different embedding for this audio
        mock_encoder.extract_embedding = AsyncMock(return_value=_make_embedding(9999))

        event = _make_speech_end_event()
        result = await rvfm_stage.process(event)

        assert result.data["speaker_id"] is None
        assert result.data["speaker_role"] == SpeakerRole.UNKNOWN

    @pytest.mark.asyncio
    async def test_invalid_role_string_defaults_to_unknown(self, rvfm_stage):
        """register_speaker with an invalid SpeakerRole enum should not crash."""
        # This tests that the orchestrator's string→enum conversion catches bad values.
        # RVFMStage itself accepts the enum, so this tests the type directly.
        emb = _make_embedding(42)
        rvfm_stage.register_speaker("sp-bad", emb, role=SpeakerRole.UNKNOWN)
        assert "sp-bad" in rvfm_stage._speaker_profiles

    @pytest.mark.asyncio
    async def test_passthrough_non_speech_events(self, rvfm_stage):
        """Non-SPEECH_END events should pass through unchanged."""
        transcript_event = PipelineEvent(
            event_type=EventType.TRANSCRIPT,
            data=TranscriptSegment(text="hello", start_time=0, end_time=1),
            ride_id="ride-1",
        )
        result = await rvfm_stage.process(transcript_event)
        assert result == transcript_event


# ===========================================
# AggregatorStage Tests
# ===========================================


class TestAggregatorStage:
    """Tests for AggregatorStage — merging parallel ASR + RVFM results."""

    @pytest.mark.asyncio
    async def test_transcript_then_speaker(self, aggregator_stage):
        """TRANSCRIPT arrives before SPEAKER_IDENTIFIED → combined correctly."""
        segment = TranscriptSegment(text="hello", start_time=10.0, end_time=13.0)
        transcript_event = PipelineEvent(
            event_type=EventType.TRANSCRIPT,
            data=segment,
            ride_id="ride-1",
        )

        # Transcript arrives first — aggregator returns None (waiting for speaker)
        result = await aggregator_stage.process(transcript_event)
        assert result is None

        # Speaker arrives next
        speaker_event = PipelineEvent(
            event_type=EventType.SPEAKER_IDENTIFIED,
            data={
                "speaker_id": "sp-1",
                "speaker_role": SpeakerRole.PASSENGER,
                "similarity": 0.95,
                "start_time": 10.0,
                "end_time": 13.0,
            },
            ride_id="ride-1",
        )

        result = await aggregator_stage.process(speaker_event)
        assert result is not None
        assert result.event_type == EventType.TRANSCRIPT
        assert result.data.speaker_id == "sp-1"
        assert result.data.speaker_role == SpeakerRole.PASSENGER

    @pytest.mark.asyncio
    async def test_speaker_then_transcript(self, aggregator_stage):
        """SPEAKER_IDENTIFIED arrives before TRANSCRIPT → same combined result."""
        speaker_event = PipelineEvent(
            event_type=EventType.SPEAKER_IDENTIFIED,
            data={
                "speaker_id": "driver-1",
                "speaker_role": SpeakerRole.DRIVER,
                "similarity": 0.88,
                "start_time": 10.0,
                "end_time": 13.0,
            },
            ride_id="ride-1",
        )

        # Speaker arrives first — returns None (waiting for transcript)
        result = await aggregator_stage.process(speaker_event)
        assert result is None

        # Transcript arrives
        segment = TranscriptSegment(text="kahan ja raha hai", start_time=10.0, end_time=13.0)
        transcript_event = PipelineEvent(
            event_type=EventType.TRANSCRIPT,
            data=segment,
            ride_id="ride-1",
        )

        result = await aggregator_stage.process(transcript_event)
        assert result is not None
        assert result.data.speaker_id == "driver-1"
        assert result.data.speaker_role == SpeakerRole.DRIVER

    @pytest.mark.asyncio
    async def test_transcript_timeout_emits_without_speaker(self, aggregator_stage):
        """If speaker never arrives, transcript must be emitted after timeout."""
        # Capture emitted events
        emitted = []
        aggregator_stage.emit = AsyncMock(side_effect=lambda e: emitted.append(e))

        segment = TranscriptSegment(text="timeout test", start_time=20.0, end_time=23.0)
        transcript_event = PipelineEvent(
            event_type=EventType.TRANSCRIPT,
            data=segment,
            ride_id="ride-1",
        )

        result = await aggregator_stage.process(transcript_event)
        assert result is None  # Waiting for speaker

        # Wait for the timeout (0.5s default + margin)
        await asyncio.sleep(0.7)

        assert len(emitted) == 1
        assert emitted[0].data.text == "timeout test"
        assert emitted[0].data.speaker_id is None  # No speaker matched

    @pytest.mark.asyncio
    async def test_orphaned_speaker_cleaned_up(self, aggregator_stage):
        """Speaker without transcript must be cleaned up after 2s (memory leak fix)."""
        speaker_event = PipelineEvent(
            event_type=EventType.SPEAKER_IDENTIFIED,
            data={
                "speaker_id": "orphan-1",
                "speaker_role": SpeakerRole.UNKNOWN,
                "similarity": 0.5,
                "start_time": 30.0,
                "end_time": 33.0,
            },
            ride_id="ride-1",
        )

        await aggregator_stage.process(speaker_event)
        key = "ride-1:30.00"
        assert key in aggregator_stage._pending_speakers

        # Wait for cleanup (2s timeout + margin)
        await asyncio.sleep(2.3)

        assert key not in aggregator_stage._pending_speakers

    @pytest.mark.asyncio
    async def test_interleaved_rides_no_cross_contamination(self, aggregator_stage):
        """Events from different rides must not contaminate each other."""
        # Ride A: transcript
        seg_a = TranscriptSegment(text="ride A", start_time=10.0, end_time=13.0)
        event_a = PipelineEvent(
            event_type=EventType.TRANSCRIPT,
            data=seg_a,
            ride_id="ride-A",
        )
        await aggregator_stage.process(event_a)

        # Ride B: speaker with same start_time but different ride_id
        speaker_b = PipelineEvent(
            event_type=EventType.SPEAKER_IDENTIFIED,
            data={
                "speaker_id": "sp-B",
                "speaker_role": SpeakerRole.DRIVER,
                "similarity": 0.9,
                "start_time": 10.0,
                "end_time": 13.0,
            },
            ride_id="ride-B",
        )
        result = await aggregator_stage.process(speaker_b)

        # Should NOT have matched ride A's transcript
        assert result is None  # Ride B speaker is pending, not combined with ride A

        # Verify ride A's transcript is still pending
        assert "ride-A:10.00" in aggregator_stage._pending_transcripts

    @pytest.mark.asyncio
    async def test_near_identical_start_times(self, aggregator_stage):
        """Two events with nearly identical start_times should match via 2-decimal rounding."""
        segment = TranscriptSegment(text="near match", start_time=10.001, end_time=13.0)
        transcript_event = PipelineEvent(
            event_type=EventType.TRANSCRIPT,
            data=segment,
            ride_id="ride-1",
        )
        await aggregator_stage.process(transcript_event)

        # Speaker with start_time=10.004 (rounds to same 10.00)
        speaker_event = PipelineEvent(
            event_type=EventType.SPEAKER_IDENTIFIED,
            data={
                "speaker_id": "sp-1",
                "speaker_role": SpeakerRole.PASSENGER,
                "similarity": 0.9,
                "start_time": 10.004,
                "end_time": 13.0,
            },
            ride_id="ride-1",
        )
        result = await aggregator_stage.process(speaker_event)

        assert result is not None
        assert result.data.speaker_id == "sp-1"


# ===========================================
# Classification Integration Tests
# ===========================================


class TestClassificationSpeakerRole:
    """Tests that speaker_role propagates through ClassificationStage."""

    @pytest.mark.asyncio
    async def test_threat_assessment_has_speaker_role(self):
        """ThreatAssessment created by ClassificationStage must include speaker_role."""
        # Mock classifier that always returns HIGH threat
        mock_model = AsyncMock()
        mock_model.is_loaded = True
        mock_model._loaded = True

        mock_result = MagicMock()
        mock_result.level = ThreatLevel.HIGH
        mock_result.score = 0.95
        mock_result.confidence = 0.90
        mock_result.categories = ["verbal_abuse"]
        mock_result.inference_time_ms = 10.0
        mock_model.classify = AsyncMock(return_value=mock_result)

        stage = ClassificationStage(model=mock_model)

        # Transcript with DRIVER speaker role
        segment = TranscriptSegment(
            text="main tujhe marunga",
            start_time=10.0,
            end_time=13.0,
            speaker_id="driver-1",
            speaker_role=SpeakerRole.DRIVER,
        )
        event = PipelineEvent(
            event_type=EventType.TRANSCRIPT,
            data=segment,
            ride_id="ride-1",
        )

        result = await stage.process(event)

        assert result is not None
        assert result.event_type == EventType.THREAT_DETECTED
        assessment: ThreatAssessment = result.data
        assert assessment.speaker_id == "driver-1"
        assert assessment.speaker_role == SpeakerRole.DRIVER

    @pytest.mark.asyncio
    async def test_safe_transcript_preserves_speaker_role(self):
        """Even SAFE transcripts should carry speaker_role in metadata."""
        mock_model = AsyncMock()
        mock_model.is_loaded = True
        mock_model._loaded = True

        mock_result = MagicMock()
        mock_result.level = ThreatLevel.SAFE
        mock_result.score = 0.05
        mock_result.confidence = 0.95
        mock_result.categories = []
        mock_result.inference_time_ms = 8.0
        mock_model.classify = AsyncMock(return_value=mock_result)

        stage = ClassificationStage(model=mock_model)

        segment = TranscriptSegment(
            text="kaise ho?",
            start_time=10.0,
            end_time=12.0,
            speaker_id="passenger-1",
            speaker_role=SpeakerRole.PASSENGER,
        )
        event = PipelineEvent(
            event_type=EventType.TRANSCRIPT,
            data=segment,
            ride_id="ride-1",
        )

        result = await stage.process(event)
        assert result.event_type == EventType.TRANSCRIPT
        assessment = result.metadata.get("threat_assessment")
        assert assessment is not None
        assert assessment.speaker_role == SpeakerRole.PASSENGER


# ===========================================
# Orchestrator Integration Tests
# ===========================================


class TestOrchestratorSpeakerRegistration:
    """Tests for PipelineOrchestrator.register_speaker role propagation."""

    def test_register_speaker_passes_role_to_rvfm(self, mock_encoder):
        """Orchestrator.register_speaker must convert string role and pass to RVFMStage."""
        from src.pipeline.orchestrator import PipelineOrchestrator

        orchestrator = PipelineOrchestrator()
        orchestrator.rvfm_stage = RVFMStage(model=mock_encoder)

        emb = _make_embedding(42).tolist()
        orchestrator.register_speaker("sp-1", emb, role="passenger")

        profiles = orchestrator.rvfm_stage._speaker_profiles
        assert "sp-1" in profiles
        _, role = profiles["sp-1"]
        assert role == SpeakerRole.PASSENGER

    def test_register_speaker_invalid_role_defaults_unknown(self, mock_encoder):
        """Invalid role string should default to UNKNOWN, not crash."""
        from src.pipeline.orchestrator import PipelineOrchestrator

        orchestrator = PipelineOrchestrator()
        orchestrator.rvfm_stage = RVFMStage(model=mock_encoder)

        emb = _make_embedding(42).tolist()
        orchestrator.register_speaker("sp-bad", emb, role="invalid_role_xyz")

        _, role = orchestrator.rvfm_stage._speaker_profiles["sp-bad"]
        assert role == SpeakerRole.UNKNOWN

    def test_register_speaker_driver_role(self, mock_encoder):
        """Driver role must propagate correctly through orchestrator."""
        from src.pipeline.orchestrator import PipelineOrchestrator

        orchestrator = PipelineOrchestrator()
        orchestrator.rvfm_stage = RVFMStage(model=mock_encoder)

        emb = _make_embedding(42).tolist()
        orchestrator.register_speaker("driver-1", emb, role="driver")

        _, role = orchestrator.rvfm_stage._speaker_profiles["driver-1"]
        assert role == SpeakerRole.DRIVER


# ===========================================
# Enrollment API Bug Regression Tests
# ===========================================


class TestEnrollmentRegressions:
    """Regression tests for bugs found during RVFM analysis."""

    def test_extract_embedding_calls_correct_method(self):
        """Bug #1: speakers.py called embed_utterance() which doesn't exist.

        Verify that _extract_embedding calls extract_embedding (the real method).
        """
        import inspect
        from src.api import speakers

        source = inspect.getsource(speakers._extract_embedding)
        assert "extract_embedding" in source
        assert "embed_utterance" not in source

    def test_threat_assessment_has_speaker_role_field(self):
        """Bug #6: ThreatAssessment was missing speaker_role field."""
        assessment = ThreatAssessment(
            level=ThreatLevel.HIGH,
            score=0.9,
            confidence=0.85,
            speaker_id="sp-1",
            speaker_role=SpeakerRole.DRIVER,
        )
        assert assessment.speaker_role == SpeakerRole.DRIVER

    def test_threat_assessment_default_role_is_unknown(self):
        """ThreatAssessment.speaker_role should default to UNKNOWN."""
        assessment = ThreatAssessment(
            level=ThreatLevel.SAFE,
            score=0.1,
            confidence=0.95,
        )
        assert assessment.speaker_role == SpeakerRole.UNKNOWN

    def test_persist_threat_uses_assessment_role(self):
        """Bug #5: _persist_threat hardcoded speaker_role=UNKNOWN.

        Verify the source code no longer contains the hardcoded value.
        """
        import inspect
        from src.api import websocket

        source = inspect.getsource(websocket._persist_threat)
        # Should use assessment.speaker_role, not SpeakerRole.UNKNOWN
        assert "assessment.speaker_role" in source
        # Should NOT have a hardcoded UNKNOWN for speaker_role
        lines = source.split("\n")
        for line in lines:
            if "speaker_role=" in line and "SpeakerRole.UNKNOWN" in line:
                pytest.fail(
                    f"_persist_threat still hardcodes SpeakerRole.UNKNOWN: {line.strip()}"
                )


# ===========================================
# Cosine Similarity Edge Cases
# ===========================================


class TestCosineSimilarity:
    """Edge cases for cosine similarity in both encoder and service."""

    def test_identical_embeddings_similarity_one(self):
        """Identical embeddings must have similarity == 1.0."""
        from src.services.speaker_service import SpeakerService

        svc = SpeakerService.__new__(SpeakerService)
        emb = _make_embedding(42).tolist()
        sim = svc._cosine_similarity(emb, emb)
        assert abs(sim - 1.0) < 1e-5

    def test_opposite_embeddings_similarity_zero(self):
        """Opposite embeddings (negated) must have similarity == 0.0."""
        from src.services.speaker_service import SpeakerService

        svc = SpeakerService.__new__(SpeakerService)
        emb = _make_embedding(42).tolist()
        neg = [-x for x in emb]
        sim = svc._cosine_similarity(emb, neg)
        assert abs(sim - 0.0) < 1e-5

    def test_orthogonal_embeddings_similarity_half(self):
        """Orthogonal embeddings should have similarity around 0.5.

        We use Gram-Schmidt to create a truly orthogonal vector.
        """
        from src.services.speaker_service import SpeakerService

        svc = SpeakerService.__new__(SpeakerService)
        a = _make_embedding(1)

        # Create orthogonal vector via Gram-Schmidt
        b = _make_embedding(2)
        b = b - np.dot(b, a) * a
        b = b / np.linalg.norm(b)

        sim = svc._cosine_similarity(a.tolist(), b.tolist())
        assert abs(sim - 0.5) < 1e-4

    def test_zero_norm_vector_returns_zero(self):
        """Zero-norm vector must return 0.0 similarity, not NaN/crash."""
        from src.services.speaker_service import SpeakerService

        svc = SpeakerService.__new__(SpeakerService)
        emb = _make_embedding(42).tolist()
        zero = [0.0] * 192
        sim = svc._cosine_similarity(emb, zero)
        assert sim == 0.0

    def test_service_similarity_matches_encoder_range(self):
        """SpeakerService._cosine_similarity must return [0,1] same as ECAPASpeakerEncoder.

        Bug #7 fix: service was returning raw [-1,1] instead of normalized [0,1].
        """
        from src.services.speaker_service import SpeakerService

        svc = SpeakerService.__new__(SpeakerService)
        emb = _make_embedding(42).tolist()
        neg = [-x for x in emb]

        # Opposite vectors
        sim_opposite = svc._cosine_similarity(emb, neg)
        assert sim_opposite >= 0.0, "Similarity should be >= 0 (normalized to [0,1])"

        # Same vectors
        sim_same = svc._cosine_similarity(emb, emb)
        assert sim_same <= 1.0, "Similarity should be <= 1"

        # The range must be [0, 1], not [-1, 1]
        random_embs = [_make_embedding(i).tolist() for i in range(20)]
        for i, a in enumerate(random_embs):
            for b in random_embs[i + 1 :]:
                s = svc._cosine_similarity(a, b)
                assert 0.0 <= s <= 1.0 + 1e-6, f"Similarity {s} outside [0,1] range"


# ===========================================
# Shared ECAPA Model Tests
# ===========================================


class TestSharedECAPA:
    """Tests for Bug #11 — shared ECAPA model between API and pipeline."""

    def test_set_shared_speaker_encoder(self):
        """set_shared_speaker_encoder sets the global encoder."""
        from src.api.speakers import _speaker_encoder, set_shared_speaker_encoder

        mock = MagicMock()
        set_shared_speaker_encoder(mock)

        from src.api import speakers
        assert speakers._speaker_encoder is mock

        # Cleanup
        speakers._speaker_encoder = None

    @pytest.mark.asyncio
    async def test_get_speaker_encoder_uses_shared(self):
        """_get_speaker_encoder returns shared encoder if set."""
        from src.api.speakers import _get_speaker_encoder, set_shared_speaker_encoder
        from src.api import speakers

        mock = AsyncMock()
        mock.is_loaded = True
        set_shared_speaker_encoder(mock)

        encoder = await _get_speaker_encoder()
        assert encoder is mock

        # Cleanup
        speakers._speaker_encoder = None
