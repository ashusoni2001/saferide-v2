"""
Threat Classification Models

Text classification models for threat detection in transcripts.
"""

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

    # Threat categories
    CATEGORIES = [
        "safe",
        "verbal_abuse",
        "threat",
        "harassment",
        "distress",
        "emergency",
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
    HingBERT-based threat classifier for Hindi/Hinglish text.

    Uses a fine-tuned HingBERT or HingRoBERTa model for
    threat detection in Hindi/English code-mixed text.

    NOTE: This requires a fine-tuned model. The base HingBERT
    will be used for demonstration, but production use requires
    training on threat classification data.
    """

    # Keywords for quick threat detection (Tier 1)
    THREAT_KEYWORDS_HI = [
        "मार", "मारूंगा", "जान से", "छोड़ूंगा नहीं",
        "बचेगा नहीं", "देख लूंगा", "खत्म", "मर",
    ]

    THREAT_KEYWORDS_EN = [
        "kill", "hurt", "attack", "danger",
        "help", "emergency", "stop", "leave me",
    ]

    def __init__(
        self,
        model_name: str = "l3cube-pune/hindi-bert-scratch",
        device: str = "cuda",
    ):
        super().__init__(
            name="hingbert_classifier",
            version="1.0",
            device=device,
        )
        self.model_name = model_name
        self._tokenizer = None
        self._classifier = None

    async def load(self) -> None:
        """Load HingBERT classifier."""
        if self._loaded:
            return

        try:
            from transformers import AutoTokenizer, AutoModelForSequenceClassification
            import torch

            logger.info(f"Loading HingBERT classifier: {self.model_name}")

            # Check CUDA availability
            if self.device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA not available, falling back to CPU")
                self.device = "cpu"

            # Load tokenizer
            self._tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                cache_dir=str(settings.models_dir / "hingbert"),
            )

            # Load model
            # NOTE: For production, this should be a fine-tuned classifier
            # For now, we'll use the base model and add rule-based classification
            self._model = AutoModelForSequenceClassification.from_pretrained(
                self.model_name,
                num_labels=len(self.CATEGORIES),
                cache_dir=str(settings.models_dir / "hingbert"),
                ignore_mismatched_sizes=True,  # For demo with base model
            )

            if self.device == "cuda":
                self._model = self._model.cuda()

            self._model.eval()
            self._loaded = True
            self._memory_mb = 500.0  # Approximate

            logger.info(
                f"HingBERT classifier loaded successfully",
                extra={"device": self.device},
            )

        except Exception as e:
            logger.error(f"Failed to load HingBERT: {e}")
            raise ModelLoadError("hingbert_classifier", str(e))

    async def unload(self) -> None:
        """Unload HingBERT classifier."""
        if not self._loaded:
            return

        import torch

        self._model = None
        self._tokenizer = None

        if self.device == "cuda":
            torch.cuda.empty_cache()

        self._loaded = False
        logger.info("HingBERT classifier unloaded")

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
        1. Keyword spotting for immediate threats
        2. BERT-based classification for nuanced analysis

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
                # High-priority threat detected via keywords
                inference_time = (time.perf_counter() - start_time) * 1000

                return ClassificationResult(
                    level=keyword_result["level"],
                    score=keyword_result["score"],
                    confidence=0.95,  # High confidence for keyword matches
                    categories=keyword_result["categories"],
                    probabilities={cat: 0.0 for cat in self.CATEGORIES},
                    inference_time_ms=inference_time,
                )

            # Tier 2: BERT-based classification
            # Tokenize
            inputs = self._tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=512,
                padding=True,
            )

            if self.device == "cuda":
                inputs = {k: v.cuda() for k, v in inputs.items()}

            # Inference
            with torch.no_grad():
                outputs = self._model(**inputs)
                logits = outputs.logits
                probs = torch.softmax(logits, dim=-1)

            # Get probabilities
            probs_np = probs.cpu().numpy()[0]
            probabilities = {
                cat: float(prob)
                for cat, prob in zip(self.CATEGORIES, probs_np)
            }

            # Calculate overall threat score
            # Weight non-safe categories
            threat_score = 1.0 - probabilities.get("safe", 0.0)

            # Get detected categories (above threshold)
            threshold = 0.3
            categories = [
                cat for cat, prob in probabilities.items()
                if prob >= threshold and cat != "safe"
            ]

            # If no specific threat category is confident enough, the model
            # isn't detecting any real threat — treat as safe.
            # This handles untrained/base models that output near-uniform
            # probabilities, producing misleadingly high aggregate scores.
            if not categories:
                threat_score = probabilities.get("safe", 0.0)
                level = ThreatLevel.SAFE
            else:
                level = self._score_to_level(threat_score)

            # Calculate confidence (max probability)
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
