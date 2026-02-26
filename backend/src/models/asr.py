"""
Automatic Speech Recognition (ASR) Models

ASR model wrappers for transcribing speech to text.
"""

import asyncio
import re
from abc import abstractmethod
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
import numpy as np

from src.core import get_logger, settings
from src.core.types import ModelType, TranscriptSegment
from src.core.exceptions import ModelLoadError, ModelInferenceError
from .base import BaseModel

logger = get_logger(__name__)


@dataclass
class ASRResult:
    """Result from ASR inference."""

    text: str
    segments: list[TranscriptSegment]
    language: str
    language_probability: float
    duration: float
    inference_time_ms: float


class ASRModel(BaseModel):
    """
    Abstract base class for ASR models.

    ASR models transcribe audio to text.
    """

    def __init__(
        self,
        name: str,
        version: str = "1.0",
        device: str = "cuda",
        language: Optional[str] = None,
    ):
        super().__init__(
            model_type=ModelType.ASR,
            name=name,
            version=version,
            device=device,
        )
        self.language = language

    @abstractmethod
    async def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: Optional[str] = None,
    ) -> ASRResult:
        """
        Transcribe audio to text.

        Args:
            audio: Audio samples as numpy array
            sample_rate: Audio sample rate
            language: Optional language hint

        Returns:
            ASRResult with transcription
        """
        pass


class WhisperASR(ASRModel):
    """
    Whisper ASR implementation using faster-whisper.

    Uses CTranslate2 for optimized inference.
    """

    # Known Whisper hallucination patterns — these appear when audio is
    # silent, noisy, or too short for meaningful transcription.
    HALLUCINATION_PATTERNS = [
        re.compile(r"^(.{1,5})\1{3,}$"),           # Same short phrase repeated 4+ times
        re.compile(r"^[\s।\.,!?\-]+$"),             # Only punctuation/whitespace
        re.compile(r"^(Thanks for watching|Subscribe|Like and subscribe)", re.IGNORECASE),
        re.compile(r"^(ご視聴ありがとうございました|字幕|請訂閱)"),  # Common CJK hallucinations
        re.compile(r"^(Sottotitoli|Sous-titres|Untertitel)", re.IGNORECASE),  # Subtitle hallucinations
    ]

    # Hinglish context prompt — helps Whisper understand the domain and
    # output style. This is style conditioning, not instruction following.
    # Only the last 224 tokens are used by the decoder.
    INITIAL_PROMPT = (
        "Yeh ride mein driver aur passenger ki baatcheet hai. "
        "Hindi aur English mixed conversation."
    )

    def __init__(
        self,
        model_size: str = "large-v3-turbo",
        device: str = "cuda",
        compute_type: str = "float16",
        language: Optional[str] = None,
    ):
        super().__init__(
            name=f"whisper_{model_size}",
            version="1.0",
            device=device,
            language=language,
        )
        self.model_size = model_size
        self.compute_type = compute_type

    async def load(self) -> None:
        """Load Whisper model."""
        if self._loaded:
            return

        try:
            from faster_whisper import WhisperModel
            import torch

            logger.info(f"Loading Whisper {self.model_size} model...")

            # Check CUDA availability
            if self.device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA not available, falling back to CPU")
                self.device = "cpu"
                self.compute_type = "int8"

            # Load model
            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
                download_root=str(settings.models_dir / "whisper"),
            )

            self._loaded = True

            # Estimate memory usage
            memory_estimates = {
                "tiny": 150,
                "base": 300,
                "small": 600,
                "medium": 1500,
                "large-v2": 3000,
                "large-v3": 3000,
                "large-v3-turbo": 2500,
                "turbo": 2500,
            }
            self._memory_mb = memory_estimates.get(self.model_size, 1000)

            logger.info(
                f"Whisper {self.model_size} loaded successfully",
                extra={
                    "device": self.device,
                    "compute_type": self.compute_type,
                    "memory_mb": self._memory_mb,
                },
            )

        except Exception as e:
            logger.error(f"Failed to load Whisper: {e}")
            raise ModelLoadError(f"whisper_{self.model_size}", str(e))

    async def unload(self) -> None:
        """Unload Whisper model."""
        if not self._loaded:
            return

        import torch

        self._model = None

        if self.device == "cuda":
            torch.cuda.empty_cache()

        self._loaded = False
        logger.info(f"Whisper {self.model_size} unloaded")

    async def infer(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: Optional[str] = None,
    ) -> ASRResult:
        """Run ASR inference."""
        return await self.transcribe(audio, sample_rate, language)

    async def transcribe(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        language: Optional[str] = None,
    ) -> ASRResult:
        """
        Transcribe audio to text using Whisper.

        Args:
            audio: Audio samples as numpy array (float32, -1 to 1)
            sample_rate: Audio sample rate (will resample if needed)
            language: Language hint (None for auto-detect)

        Returns:
            ASRResult with transcription and segments
        """
        await self.ensure_loaded()

        import time

        start_time = time.perf_counter()

        try:
            # Resample if needed
            if sample_rate != 16000:
                import librosa
                audio = librosa.resample(
                    audio,
                    orig_sr=sample_rate,
                    target_sr=16000,
                )

            # Ensure float32
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)

            # Normalize if needed
            if audio.max() > 1.0 or audio.min() < -1.0:
                audio = audio / max(abs(audio.max()), abs(audio.min()))

            # Log audio quality metrics for debugging
            rms = float(np.sqrt(np.mean(audio ** 2)))
            peak = float(np.max(np.abs(audio)))
            duration_s = len(audio) / 16000
            logger.info(
                f"ASR input: {duration_s:.2f}s, RMS={rms:.4f}, peak={peak:.4f}, "
                f"samples={len(audio)}"
            )

            # Skip audio that's too quiet (likely silence/noise the VAD missed)
            if rms < 0.005:
                logger.warning(f"ASR: skipping near-silent audio (RMS={rms:.4f})")
                return ASRResult(
                    text="",
                    segments=[],
                    language="unknown",
                    language_probability=0.0,
                    duration=duration_s,
                    inference_time_ms=0.0,
                )

            # Run transcription in a thread pool to avoid blocking the event loop.
            # faster-whisper's transcribe() is synchronous/CPU-bound (0.5-5s).
            segments, full_text_parts, info = await asyncio.to_thread(
                self._transcribe_sync, audio, language
            )

            full_text = " ".join(full_text_parts)

            # Post-filter: detect and discard Whisper hallucinations
            if full_text.strip() and self._is_hallucination(full_text):
                logger.warning(
                    f"ASR: filtered hallucination: \"{full_text}\" "
                    f"(lang={info.language}, prob={info.language_probability:.2f})"
                )
                full_text = ""
                segments = []

            inference_time = (time.perf_counter() - start_time) * 1000

            result = ASRResult(
                text=full_text,
                segments=segments,
                language=info.language,
                language_probability=info.language_probability,
                duration=info.duration,
                inference_time_ms=inference_time,
            )

            logger.debug(
                f"Transcription complete",
                extra={
                    "text_length": len(full_text),
                    "segments": len(segments),
                    "language": info.language,
                    "inference_ms": inference_time,
                },
            )

            return result

        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            raise ModelInferenceError(f"whisper_{self.model_size}", str(e))

    def _transcribe_sync(
        self,
        audio: np.ndarray,
        language: Optional[str],
    ) -> tuple[list[TranscriptSegment], list[str], object]:
        """
        Synchronous Whisper transcription — runs in a thread pool.

        Returns:
            Tuple of (segments, full_text_parts, info)
        """
        # Language: use explicit hint if provided, else auto-detect (None).
        # Empty string or None both resolve to None (auto-detect).
        lang = language if language else (self.language if self.language else None)

        segments_iter, info = self._model.transcribe(
            audio,
            language=lang,
            task="transcribe",
            beam_size=5,
            word_timestamps=False,
            # Do NOT use Whisper's internal VAD — Silero VAD upstream already
            # segments speech. Double VAD cuts off speech aggressively.
            vad_filter=False,
            # Disable conditioning on previous text — prevents hallucination
            # loops where Whisper repeats the same garbage phrase.
            condition_on_previous_text=False,
            # Filter segments where Whisper thinks there's no speech.
            no_speech_threshold=0.6,
            # Filter segments with very low average log probability.
            log_prob_threshold=-1.0,
            # Style prompt — nudges Whisper toward Hinglish output style
            # and sets the domain context (ride conversation).
            initial_prompt=self.INITIAL_PROMPT,
        )

        segments = []
        full_text_parts = []

        for segment in segments_iter:
            text = segment.text.strip()
            if not text:
                continue

            # Skip segments with very low confidence (hallucination indicator)
            avg_logprob = segment.avg_logprob if hasattr(segment, 'avg_logprob') else 0.0
            no_speech_prob = segment.no_speech_prob if hasattr(segment, 'no_speech_prob') else 0.0

            if avg_logprob < -1.0 and no_speech_prob > 0.5:
                logger.debug(
                    f"ASR: skipping low-confidence segment: \"{text}\" "
                    f"(avg_logprob={avg_logprob:.2f}, no_speech={no_speech_prob:.2f})"
                )
                continue

            transcript_segment = TranscriptSegment(
                text=text,
                start_time=segment.start,
                end_time=segment.end,
                confidence=avg_logprob,
                language=info.language,
            )
            segments.append(transcript_segment)
            full_text_parts.append(text)

        return segments, full_text_parts, info

    def _is_hallucination(self, text: str) -> bool:
        """
        Detect common Whisper hallucination patterns.

        Whisper hallucinates on silent/noisy audio, producing:
        - Repeated phrases ("Thank you. Thank you. Thank you.")
        - YouTube-style phrases ("Thanks for watching", "Subscribe")
        - Foreign subtitle markers
        - Single repeated characters
        """
        text = text.strip()
        if not text:
            return True

        # Check against known hallucination patterns
        for pattern in self.HALLUCINATION_PATTERNS:
            if pattern.search(text):
                return True

        # Check for excessive repetition: if any word appears > 60% of all words
        words = text.split()
        if len(words) >= 4:
            from collections import Counter
            counts = Counter(words)
            most_common_count = counts.most_common(1)[0][1]
            if most_common_count / len(words) > 0.6:
                return True

        return False

    async def transcribe_with_diarization(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
        speaker_embeddings: Optional[dict[str, list[float]]] = None,
    ) -> ASRResult:
        """
        Transcribe with speaker-attributed segments.

        This method is meant to work with RVFM for speaker identification.

        Args:
            audio: Audio samples
            sample_rate: Audio sample rate
            speaker_embeddings: Dict of speaker_id -> embedding for matching

        Returns:
            ASRResult with speaker-attributed segments
        """
        # For now, just use regular transcription
        # Speaker attribution will be done by RVFM pipeline stage
        return await self.transcribe(audio, sample_rate)
