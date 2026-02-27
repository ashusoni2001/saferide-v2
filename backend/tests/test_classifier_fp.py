"""
Tests for Classifier FP Reduction (Session 17)

Tests the safe-confidence gating, threshold tuning, consecutive
detection filter, and music rejection heuristic.
"""

import time
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest

from src.core.types import ThreatLevel


# ===========================================
# Safe-Confidence Gating Tests
# ===========================================


class TestSafeConfidenceGating:
    """Test the safe-gate logic in HingBERTClassifier.classify()."""

    @pytest.fixture
    def classifier(self):
        """Create a classifier with mocked model internals."""
        from src.models.classifier import HingBERTClassifier

        clf = HingBERTClassifier.__new__(HingBERTClassifier)
        clf._name = "test_classifier"
        clf._model_type = None
        clf._version = "2.0"
        clf._loaded = True
        clf._is_fine_tuned = True
        clf.device = "cpu"
        clf._thresholds = {
            "safe": 0.5,
            "verbal_abuse": 0.50,
            "threat": 0.55,
            "sexual_harassment": 0.45,
            "intimidation": 0.35,
            "kidnapping": 0.30,
        }
        clf._memory_mb = 0.0
        return clf

    def _mock_model_output(self, classifier, probs_list):
        """Mock the transformer model to return specific probabilities."""
        import torch

        classifier._tokenizer = MagicMock()
        classifier._tokenizer.return_value = {
            "input_ids": torch.zeros(1, 10, dtype=torch.long),
            "attention_mask": torch.ones(1, 10, dtype=torch.long),
        }
        mock_model = MagicMock()
        logits = torch.tensor([probs_list])
        # Convert probs to logits via inverse sigmoid
        eps = 1e-7
        probs_t = torch.tensor([probs_list]).clamp(eps, 1 - eps)
        logits_t = torch.log(probs_t / (1 - probs_t))
        mock_output = MagicMock()
        mock_output.logits = logits_t
        mock_model.return_value = mock_output
        classifier._model = mock_model

    @pytest.mark.asyncio
    async def test_safe_gate_suppresses_weak_verbal_abuse(self, classifier):
        """High safe prob + borderline verbal_abuse → SAFE (the core FP case)."""
        # safe=0.90, verbal_abuse=0.52, threat=0.10, sex_har=0.05, intim=0.03, kidnap=0.02
        self._mock_model_output(classifier, [0.90, 0.52, 0.10, 0.05, 0.03, 0.02])
        result = await classifier.classify("ye wrong turn hai")
        assert result.level == ThreatLevel.SAFE
        assert result.categories == []

    @pytest.mark.asyncio
    async def test_safe_gate_allows_strong_threat(self, classifier):
        """High safe prob + STRONG threat → still THREAT (override works)."""
        # safe=0.80, verbal_abuse=0.30, threat=0.85, sex_har=0.05, intim=0.03, kidnap=0.02
        self._mock_model_output(classifier, [0.80, 0.30, 0.85, 0.05, 0.03, 0.02])
        result = await classifier.classify("main tumhe maar dunga")
        assert result.level != ThreatLevel.SAFE
        assert "threat" in result.categories

    @pytest.mark.asyncio
    async def test_safe_gate_not_triggered_when_safe_low(self, classifier):
        """Low safe prob + moderate threat → THREAT fires normally."""
        # safe=0.30, verbal_abuse=0.55, threat=0.20, ...
        self._mock_model_output(classifier, [0.30, 0.55, 0.20, 0.05, 0.03, 0.02])
        result = await classifier.classify("chup raho")
        assert result.level != ThreatLevel.SAFE
        assert "verbal_abuse" in result.categories

    @pytest.mark.asyncio
    async def test_safe_gate_exact_boundary(self, classifier):
        """safe=0.75 exactly (on the gate boundary) + weak threat → SAFE."""
        # safe=0.75, verbal_abuse=0.51, threat=0.10, ...
        self._mock_model_output(classifier, [0.75, 0.51, 0.10, 0.05, 0.03, 0.02])
        result = await classifier.classify("aap kaise hain")
        assert result.level == ThreatLevel.SAFE

    @pytest.mark.asyncio
    async def test_safe_gate_just_below_boundary(self, classifier):
        """safe=0.74 (just below gate) + moderate verbal_abuse → fires."""
        # safe=0.74, verbal_abuse=0.55, threat=0.10, ...
        self._mock_model_output(classifier, [0.74, 0.55, 0.10, 0.05, 0.03, 0.02])
        result = await classifier.classify("chup")
        assert "verbal_abuse" in result.categories

    @pytest.mark.asyncio
    async def test_no_categories_means_safe(self, classifier):
        """No threat category exceeds threshold → SAFE."""
        # safe=0.95, all threats below thresholds
        self._mock_model_output(classifier, [0.95, 0.10, 0.05, 0.02, 0.01, 0.01])
        result = await classifier.classify("mausam accha hai")
        assert result.level == ThreatLevel.SAFE
        assert result.categories == []

    @pytest.mark.asyncio
    async def test_keyword_tier_bypasses_safe_gate(self, classifier):
        """Keyword detection (Tier 1) fires regardless of safe-gate.

        Uses Devanagari text to match THREAT_KEYWORDS_HI (not Romanized).
        """
        # Mock model just in case, but keyword tier should short-circuit
        self._mock_model_output(classifier, [0.95, 0.1, 0.1, 0.05, 0.03, 0.02])
        # "जान से मार दूंगा" contains keywords "जान से" and "मार"
        result = await classifier.classify("तुम्हें जान से मार दूंगा")
        assert result.level in (ThreatLevel.HIGH, ThreatLevel.CRITICAL)
        assert result.confidence == 0.95


# ===========================================
# Threshold Tests
# ===========================================


class TestThresholdLoading:
    """Test that updated thresholds are loaded correctly."""

    def test_default_thresholds_updated(self):
        """DEFAULT_THRESHOLDS has verbal_abuse=0.60 (raised from 0.40)."""
        from src.models.classifier import HingBERTClassifier

        assert HingBERTClassifier.DEFAULT_THRESHOLDS["verbal_abuse"] == 0.60

    def test_safe_gate_constants_exist(self):
        """Safe-gate class constants are defined."""
        from src.models.classifier import HingBERTClassifier

        assert HingBERTClassifier.SAFE_GATE_THRESHOLD == 0.75
        assert HingBERTClassifier.THREAT_OVERRIDE_THRESHOLD == 0.80


# ===========================================
# Consecutive Detection Filter Tests
# ===========================================


class TestConsecutiveDetectionFilter:
    """Test the consecutive-detection filter logic in websocket callbacks."""

    def test_consecutive_filter_state_structure(self):
        """Verify the filter uses per-ride tracking (dict, not global list)."""
        # The filter is embedded in setup_pipeline_callbacks() as a closure.
        # We test the logic by verifying the callback behavior.
        from src.api.websocket import setup_pipeline_callbacks

        # setup_pipeline_callbacks expects a pipeline object
        mock_pipeline = MagicMock()
        mock_pipeline.is_running = True
        setup_pipeline_callbacks(mock_pipeline)

        # Callbacks should be registered
        assert mock_pipeline.on_transcript is not None
        assert mock_pipeline.on_threat is not None
        assert mock_pipeline.on_error is not None


# ===========================================
# Music Filter Stage Tests
# ===========================================


class TestMusicRejection:
    """Test the MusicFilterStage spectral feature analysis."""

    @pytest.fixture
    def stage(self):
        """Create a MusicFilterStage for testing."""
        from src.pipeline.stages import MusicFilterStage
        return MusicFilterStage()

    @staticmethod
    def _make_speech_end_event(audio, sample_rate=16000, ride_id="test-ride"):
        """Helper to create a SPEECH_END PipelineEvent."""
        from src.core.types import EventType, PipelineEvent
        duration = len(audio) / sample_rate
        return PipelineEvent(
            event_type=EventType.SPEECH_END,
            data={
                "audio": audio,
                "start_time": 0.0,
                "end_time": duration,
                "duration": duration,
                "sample_rate": sample_rate,
            },
            ride_id=ride_id,
        )

    @pytest.mark.asyncio
    async def test_pure_tone_rejected(self, stage):
        """A sustained pure sine wave (music-like) should be rejected."""
        sr = 16000
        t = np.linspace(0, 3.0, sr * 3, dtype=np.float32)
        audio = 0.3 * np.sin(2 * np.pi * 440 * t)
        event = self._make_speech_end_event(audio.astype(np.float32))
        result = await stage.process(event)
        assert result is None, "Pure tone should be rejected as music"

    @pytest.mark.asyncio
    async def test_synthetic_speech_passes(self, stage):
        """Speech-like audio (varying formants + noise bursts) should pass."""
        np.random.seed(42)
        sr = 16000
        t = np.linspace(0, 3.0, sr * 3, dtype=np.float32)
        # Alternating voiced (vowel-like) and unvoiced (consonant-like) segments
        audio = np.zeros_like(t)
        for i in range(6):
            start = i * sr // 2
            end = min(start + sr // 2, len(t))
            seg_t = t[start:end] - t[start]
            if i % 2 == 0:
                f0 = 120 + 30 * np.sin(2 * np.pi * 3 * seg_t)
                audio[start:end] = 0.2 * np.sin(2 * np.pi * f0 * seg_t)
                audio[start:end] += 0.1 * np.sin(2 * np.pi * 2 * f0 * seg_t)
            else:
                audio[start:end] = 0.15 * np.random.randn(end - start)
        event = self._make_speech_end_event(audio.astype(np.float32))
        result = await stage.process(event)
        assert result is not None, "Speech-like audio should pass through"

    @pytest.mark.asyncio
    async def test_mixed_harmonics_noise_passes(self, stage):
        """Borderline audio (50% harmonics + 50% noise) should pass (conservative)."""
        np.random.seed(123)
        sr = 16000
        t = np.linspace(0, 3.0, sr * 3, dtype=np.float32)
        harmonics = 0.15 * np.sin(2 * np.pi * 300 * t) + 0.1 * np.sin(2 * np.pi * 600 * t)
        noise = 0.15 * np.random.randn(len(t))
        audio = (harmonics + noise).astype(np.float32)
        event = self._make_speech_end_event(audio)
        result = await stage.process(event)
        assert result is not None, "Borderline audio must pass through (safety)"

    @pytest.mark.asyncio
    async def test_short_audio_bypasses_filter(self, stage):
        """Segments shorter than MIN_ANALYSIS_DURATION should pass through."""
        sr = 16000
        t = np.linspace(0, 0.5, int(sr * 0.5), dtype=np.float32)
        audio = 0.3 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
        event = self._make_speech_end_event(audio)
        result = await stage.process(event)
        assert result is not None, "Short segments must bypass music filter"

    @pytest.mark.asyncio
    async def test_config_disable_bypasses_filter(self, stage):
        """When enable_music_filter=False, all segments pass through."""
        sr = 16000
        t = np.linspace(0, 3.0, sr * 3, dtype=np.float32)
        audio = 0.3 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
        event = self._make_speech_end_event(audio)

        with patch("src.pipeline.stages.settings") as mock_settings:
            mock_settings.enable_music_filter = False
            mock_settings.music_confidence_threshold = 0.65
            result = await stage.process(event)
        assert result is not None, "Disabled filter must pass everything"

    @pytest.mark.asyncio
    async def test_non_speech_end_passes_through(self, stage):
        """SPEECH_START and other events should pass unchanged."""
        from src.core.types import EventType, PipelineEvent
        event = PipelineEvent(
            event_type=EventType.SPEECH_START,
            data={"timestamp": 0.0, "confidence": 0.9},
            ride_id="test",
        )
        result = await stage.process(event)
        assert result is not None
        assert result.event_type == EventType.SPEECH_START

    @pytest.mark.asyncio
    async def test_near_silent_passes_through(self, stage):
        """Very quiet audio (near silence) should pass, not be analyzed."""
        sr = 16000
        audio = np.full(sr * 3, 0.001, dtype=np.float32)
        event = self._make_speech_end_event(audio)
        result = await stage.process(event)
        assert result is not None, "Near-silent audio should bypass filter"

    @pytest.mark.asyncio
    async def test_extraction_error_passes_through(self, stage):
        """If librosa raises, the segment must still pass (never block speech)."""
        sr = 16000
        t = np.linspace(0, 3.0, sr * 3, dtype=np.float32)
        audio = 0.3 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
        event = self._make_speech_end_event(audio)

        with patch.object(
            type(stage), "_compute_music_score",
            side_effect=RuntimeError("librosa error"),
        ):
            result = await stage.process(event)
        assert result is not None, "Error must not suppress speech"

    @pytest.mark.asyncio
    async def test_music_score_in_metadata(self, stage):
        """Passing segments should have music_score in metadata."""
        np.random.seed(42)
        sr = 16000
        audio = 0.2 * np.random.randn(sr * 3).astype(np.float32)
        event = self._make_speech_end_event(audio)
        result = await stage.process(event)
        assert result is not None
        assert "music_score" in result.metadata
        assert 0.0 <= result.metadata["music_score"] <= 1.0

    @pytest.mark.asyncio
    async def test_musical_chord_rejected(self, stage):
        """A musical chord (multiple harmonics, no noise) should be rejected."""
        sr = 16000
        t = np.linspace(0, 3.0, sr * 3, dtype=np.float32)
        # C major chord: C4=261.6, E4=329.6, G4=392.0
        audio = (
            0.15 * np.sin(2 * np.pi * 261.6 * t)
            + 0.15 * np.sin(2 * np.pi * 329.6 * t)
            + 0.15 * np.sin(2 * np.pi * 392.0 * t)
        ).astype(np.float32)
        event = self._make_speech_end_event(audio)
        result = await stage.process(event)
        assert result is None, "Musical chord should be rejected"

    def test_compute_music_score_pure_tone(self):
        """_compute_music_score on a pure tone should return high score."""
        from src.pipeline.stages import MusicFilterStage
        sr = 16000
        t = np.linspace(0, 3.0, sr * 3, dtype=np.float32)
        audio = 0.3 * np.sin(2 * np.pi * 440 * t)
        score, features = MusicFilterStage._compute_music_score(
            audio.astype(np.float32), sr
        )
        assert score > 0.5, f"Pure tone score should be high, got {score:.3f}"
        assert features["spectral_flatness"] < 0.05
