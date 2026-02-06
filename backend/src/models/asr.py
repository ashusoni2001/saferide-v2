"""
Automatic Speech Recognition (ASR) Models

ASR model wrappers for transcribing speech to text.
"""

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
        language: str = "hi",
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

    def __init__(
        self,
        model_size: str = "small",
        device: str = "cuda",
        compute_type: str = "float16",
        language: str = "hi",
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

            # Transcribe
            # vad_filter=False because the pipeline already has its own VAD stage
            # that segments speech. Double-VAD can drop valid speech.
            segments_iter, info = self._model.transcribe(
                audio,
                language=language or self.language,
                task="transcribe",
                beam_size=5,
                word_timestamps=False,
                vad_filter=False,
            )

            # Collect segments
            segments = []
            full_text_parts = []

            for segment in segments_iter:
                transcript_segment = TranscriptSegment(
                    text=segment.text.strip(),
                    start_time=segment.start,
                    end_time=segment.end,
                    confidence=segment.avg_logprob if hasattr(segment, 'avg_logprob') else 0.0,
                    language=info.language,
                )
                segments.append(transcript_segment)
                full_text_parts.append(segment.text.strip())

            full_text = " ".join(full_text_parts)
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
