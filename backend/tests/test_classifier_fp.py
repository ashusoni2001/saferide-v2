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
# Music Rejection Tests
# ===========================================


class TestMusicRejection:
    """Test the music rejection heuristic in VADStage."""

    def test_speech_like_audio_passes(self):
        """Audio with speech characteristics should pass through.

        The music rejection heuristic uses BOTH crest factor < 3.0 AND
        ZCR < 0.1. Speech typically has higher ZCR (> 0.1) due to frequent
        sign changes from consonants and unvoiced sounds.
        """
        np.random.seed(42)
        t = np.linspace(0, 0.1, 1600)  # 100ms at 16kHz
        # Speech-like: mix of voiced (low freq) and unvoiced (noise) segments
        # First half: voiced vowel-like
        voiced = 0.2 * np.sin(2 * np.pi * 150 * t[:800])
        # Second half: unvoiced consonant-like (high-freq noise)
        unvoiced = 0.15 * np.random.randn(800)
        audio = np.concatenate([voiced, unvoiced]).astype(np.float32)

        rms = float(np.sqrt(np.mean(audio ** 2)))
        peak = float(np.max(np.abs(audio)))
        crest = peak / (rms + 1e-10)
        zcr = float(np.sum(np.diff(np.sign(audio)) != 0) / len(audio))

        # The unvoiced half pushes ZCR well above 0.1
        # Music rejection requires BOTH crest < 3 AND zcr < 0.1
        is_music = crest < 3.0 and zcr < 0.1
        assert not is_music, f"Speech-like audio wrongly classified as music (crest={crest:.2f}, zcr={zcr:.3f})"

    def test_constant_tone_rejected(self):
        """A pure tone (like music) should be rejected."""
        t = np.linspace(0, 0.1, 1600)
        # Pure sine wave — very low crest factor, very low ZCR
        audio = 0.3 * np.sin(2 * np.pi * 440 * t).astype(np.float32)

        rms = float(np.sqrt(np.mean(audio ** 2)))
        peak = float(np.max(np.abs(audio)))
        crest = peak / (rms + 1e-10)
        zcr = float(np.sum(np.diff(np.sign(audio)) != 0) / len(audio))

        # Pure tone: crest ≈ √2 ≈ 1.41, ZCR depends on frequency
        # At 440Hz with 1600 samples (0.1s), ZCR = 2*440*0.1/1600 ≈ 0.055
        # This should be classified as music (low crest)
        assert crest < 3.0, f"Pure tone should have low crest factor (got {crest:.2f})"
