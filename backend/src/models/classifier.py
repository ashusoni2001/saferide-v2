"""
Threat Classification Models

Text classification models for threat detection in transcripts.
Supports fine-tuned multilingual models (MuRIL, XLM-RoBERTa, etc.)
with multi-label Asymmetric Loss training.
"""

import json
from abc import abstractmethod
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
import numpy as np

from src.core import get_logger, settings
from src.core.types import ModelType, ThreatLevel
from src.core.exceptions import ModelLoadError, ModelInferenceError
from .base import BaseModel

logger = get_logger(__name__)


@dataclass
class ClassificationResult:
    """Result from threat classification."""

    level: ThreatLevel
    score: float  # Overall threat score (0.0 to 1.0)
    confidence: float  # Model confidence
    categories: list[str]  # Detected threat categories
    probabilities: dict[str, float]  # Category probabilities
    inference_time_ms: float


class ThreatClassifier(BaseModel):
    """
    Abstract base class for threat classification models.

    Classifies text for potential threats or safety concerns.
    """

    # Threat categories (multi-label — text can belong to multiple)
    CATEGORIES = [
        "safe",
        "verbal_abuse",
        "threat",
        "sexual_harassment",
        "intimidation",
        "kidnapping",
    ]

    def __init__(
        self,
        name: str,
        version: str = "1.0",
        device: str = "cuda",
    ):
        super().__init__(
            model_type=ModelType.THREAT_CLASSIFIER,
            name=name,
            version=version,
            device=device,
        )

    @abstractmethod
    async def classify(
        self,
        text: str,
        language: str = "hi",
    ) -> ClassificationResult:
        """
        Classify text for threat level.

        Args:
            text: Text to classify
            language: Language of the text

        Returns:
            ClassificationResult with threat assessment
        """
        pass

    def _score_to_level(self, score: float) -> ThreatLevel:
        """Convert score to threat level."""
        if score < 0.2:
            return ThreatLevel.SAFE
        elif score < 0.4:
            return ThreatLevel.LOW
        elif score < 0.6:
            return ThreatLevel.MEDIUM
        elif score < 0.8:
            return ThreatLevel.HIGH
        else:
            return ThreatLevel.CRITICAL


class HingBERTClassifier(ThreatClassifier):
    """
    Fine-tuned multilingual threat classifier for Hindi/Hinglish text.

    Supports fine-tuned models (MuRIL, HingRoBERTa, XLM-RoBERTa, etc.)
    trained with multi-label Asymmetric Loss on Hindi/Hinglish threat data.

    Two-tier approach:
      Tier 1: Keyword spotting for immediate high-confidence threats
      Tier 2: Fine-tuned transformer for nuanced multi-label classification

    Falls back to base model from HuggingFace Hub if no local model found.
    """

    # Keywords for quick threat detection (Tier 1)
    THREAT_KEYWORDS_HI = [
        "मार", "मारूंगा", "जान से", "छोड़ूंगा नहीं",
        "बचेगा नहीं", "देख लूंगा", "खत्म", "मर",
    ]

    THREAT_KEYWORDS_EN = [
        "kill", "hurt", "attack", "danger",
        "leave me alone", "let me go",
    ]

    # Default per-category thresholds (overridden by optimal_thresholds.json)
    DEFAULT_THRESHOLDS = {
        "safe": 0.55,
        "verbal_abuse": 0.60,        # Raised from 0.40 — biggest FP reduction lever
        "threat": 0.45,              # Balanced: catches threats without over-triggering
        "sexual_harassment": 0.30,   # Lower threshold — safety critical
        "intimidation": 0.30,        # Lower threshold — safety critical
        "kidnapping": 0.30,          # Lowest threshold — most safety critical
    }

    # Safe-confidence gating thresholds (FP reduction)
    # If safe_prob >= SAFE_GATE, suppress threat categories unless
    # at least one exceeds THREAT_OVERRIDE.
    SAFE_GATE_THRESHOLD = 0.75
    THREAT_OVERRIDE_THRESHOLD = 0.80

    def __init__(
        self,
        model_name: str = None,
        device: str = "cuda",
    ):
        super().__init__(
            name="hingbert_classifier",
            version="2.0",
            device=device,
        )
        # Resolve model path: local fine-tuned model > HuggingFace Hub
        if model_name is None:
            local_path = settings.models_dir / settings.classifier_model_path
            if local_path.exists() and (local_path / "config.json").exists():
                self.model_name = str(local_path)
                self._is_fine_tuned = True
            else:
                self.model_name = "google/muril-base-cased"
                self._is_fine_tuned = False
                logger.warning(
                    f"Fine-tuned model not found at {local_path}, "
                    f"falling back to base model: {self.model_name}"
                )
        else:
            self.model_name = model_name
            self._is_fine_tuned = Path(model_name).exists()

        self._tokenizer = None
        self._classifier = None
        self._thresholds = dict(self.DEFAULT_THRESHOLDS)

    def _load_thresholds(self) -> dict[str, float]:
        """Load per-category thresholds from training output."""
        # Check next to model
        model_path = Path(self.model_name)
        threshold_path = model_path / "optimal_thresholds.json"
        if threshold_path.exists():
            with open(threshold_path) as f:
                thresholds = json.load(f)
            logger.info(f"Loaded optimized thresholds from {threshold_path}")
            return thresholds

        # Check training outputs directory
        training_threshold_path = (
            settings.models_dir.parent / "training" / "outputs" / "optimal_thresholds.json"
        )
        if training_threshold_path.exists():
            with open(training_threshold_path) as f:
                thresholds = json.load(f)
            logger.info(f"Loaded optimized thresholds from {training_threshold_path}")
            return thresholds

        logger.info("No optimized thresholds found, using defaults")
        return dict(self.DEFAULT_THRESHOLDS)

    async def load(self) -> None:
        """Load the threat classifier model."""
        if self._loaded:
            return

        try:
            from transformers import AutoTokenizer, AutoModelForSequenceClassification
            import torch

            logger.info(f"Loading threat classifier: {self.model_name}")
            logger.info(f"  Fine-tuned: {self._is_fine_tuned}")

            # Check CUDA availability
            if self.device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA not available, falling back to CPU")
                self.device = "cpu"

            # Load tokenizer
            self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)

            # Load model
            if self._is_fine_tuned:
                # Fine-tuned model — correct architecture, no size mismatches
                self._model = AutoModelForSequenceClassification.from_pretrained(
                    self.model_name,
                )
            else:
                # Base model fallback — needs num_labels override
                self._model = AutoModelForSequenceClassification.from_pretrained(
                    self.model_name,
                    num_labels=len(self.CATEGORIES),
                    ignore_mismatched_sizes=True,
                )

            if self.device == "cuda":
                self._model = self._model.cuda()

            self._model.eval()
            self._loaded = True
            self._memory_mb = 900.0 if self._is_fine_tuned else 500.0

            # Load optimized thresholds
            self._thresholds = self._load_thresholds()

            logger.info(
                f"Threat classifier loaded successfully",
                extra={"device": self.device, "fine_tuned": self._is_fine_tuned},
            )

        except Exception as e:
            logger.error(f"Failed to load threat classifier: {e}")
            raise ModelLoadError("hingbert_classifier", str(e))

    async def unload(self) -> None:
        """Unload the classifier."""
        if not self._loaded:
            return

        import torch

        self._model = None
        self._tokenizer = None

        if self.device == "cuda":
            torch.cuda.empty_cache()

        self._loaded = False
        logger.info("Threat classifier unloaded")

    async def infer(self, text: str, language: str = "hi") -> ClassificationResult:
        """Run classification inference."""
        return await self.classify(text, language)

    async def classify(
        self,
        text: str,
        language: str = "hi",
    ) -> ClassificationResult:
        """
        Classify text for threat level.

        Uses a multi-tier approach:
        1. Keyword spotting for immediate threats (fast, high confidence)
        2. Fine-tuned transformer for nuanced multi-label analysis

        Args:
            text: Text to classify (Hindi, English, or Hinglish)
            language: Primary language of the text

        Returns:
            ClassificationResult with threat assessment
        """
        await self.ensure_loaded()

        import time
        import torch

        start_time = time.perf_counter()

        try:
            # Tier 1: Quick keyword check
            keyword_result = self._keyword_check(text)

            if keyword_result["detected"]:
                inference_time = (time.perf_counter() - start_time) * 1000
                return ClassificationResult(
                    level=keyword_result["level"],
                    score=keyword_result["score"],
                    confidence=0.95,
                    categories=keyword_result["categories"],
                    probabilities={cat: 0.0 for cat in self.CATEGORIES},
                    inference_time_ms=inference_time,
                )

            # Tier 2: Transformer-based classification
            inputs = self._tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=128,
                padding=True,
            )

            if self.device == "cuda":
                inputs = {k: v.cuda() for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self._model(**inputs)
                logits = outputs.logits
                # Multi-label: sigmoid (not softmax)
                probs = torch.sigmoid(logits)

            probs_np = probs.cpu().numpy()[0]
            probabilities = {
                cat: float(prob)
                for cat, prob in zip(self.CATEGORIES, probs_np)
            }

            # Multi-label thresholding with per-category thresholds
            categories = [
                cat for cat, prob in probabilities.items()
                if prob >= self._thresholds.get(cat, 0.5) and cat != "safe"
            ]

            # Safe-confidence gating (Session 17 — FP reduction)
            # If model is highly confident text is safe, suppress weak/borderline
            # threat signals. Only allow threats that strongly override safe.
            safe_prob = probabilities.get("safe", 0.0)
            if safe_prob >= self.SAFE_GATE_THRESHOLD and categories:
                strong_threats = [
                    cat for cat in categories
                    if probabilities.get(cat, 0.0) >= self.THREAT_OVERRIDE_THRESHOLD
                ]
                if not strong_threats:
                    logger.debug(
                        f"Safe-gate suppressed: safe={safe_prob:.3f}, "
                        f"suppressed_categories={categories}"
                    )
                    categories = []

            # Threat score = max of non-safe probabilities
            threat_probs = [
                prob for cat, prob in probabilities.items() if cat != "safe"
            ]
            threat_score = max(threat_probs) if threat_probs else 0.0

            # If no threat category triggered and safe prob is high, it's safe
            if not categories:
                if not self._is_fine_tuned:
                    # Unfine-tuned model: default to safe (Session 8 workaround)
                    threat_score = probabilities.get("safe", 0.0)
                    level = ThreatLevel.SAFE
                else:
                    level = ThreatLevel.SAFE
            else:
                level = self._score_to_level(threat_score)

            confidence = float(probs_np.max())
            inference_time = (time.perf_counter() - start_time) * 1000

            result = ClassificationResult(
                level=level,
                score=threat_score,
                confidence=confidence,
                categories=categories,
                probabilities=probabilities,
                inference_time_ms=inference_time,
            )

            logger.debug(
                f"Classification complete",
                extra={
                    "level": level.value,
                    "score": threat_score,
                    "categories": categories,
                    "inference_ms": inference_time,
                },
            )

            return result

        except Exception as e:
            logger.error(f"Classification failed: {e}")
            raise ModelInferenceError("hingbert_classifier", str(e))

    def _keyword_check(self, text: str) -> dict:
        """
        Quick keyword-based threat detection.

        Args:
            text: Text to check

        Returns:
            Dict with detection results
        """
        text_lower = text.lower()

        detected_keywords = []

        # Check Hindi keywords
        for keyword in self.THREAT_KEYWORDS_HI:
            if keyword in text:
                detected_keywords.append(keyword)

        # Check English keywords
        for keyword in self.THREAT_KEYWORDS_EN:
            if keyword in text_lower:
                detected_keywords.append(keyword)

        if not detected_keywords:
            return {"detected": False}

        # Determine severity based on keywords
        high_severity_keywords = ["kill", "मार", "जान से", "emergency"]
        is_high_severity = any(
            kw in detected_keywords or kw in text_lower
            for kw in high_severity_keywords
        )

        return {
            "detected": True,
            "level": ThreatLevel.CRITICAL if is_high_severity else ThreatLevel.HIGH,
            "score": 0.95 if is_high_severity else 0.75,
            "categories": ["threat"] if is_high_severity else ["verbal_abuse"],
            "keywords": detected_keywords,
        }

    async def classify_batch(
        self,
        texts: list[str],
        language: str = "hi",
    ) -> list[ClassificationResult]:
        """
        Classify multiple texts in a batch.

        Args:
            texts: List of texts to classify
            language: Primary language

        Returns:
            List of ClassificationResults
        """
        results = []
        for text in texts:
            result = await self.classify(text, language)
            results.append(result)
        return results
