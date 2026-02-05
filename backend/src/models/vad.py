"""
Voice Activity Detection (VAD) Models

VAD model wrappers for detecting speech in audio.
"""

from abc import abstractmethod
from pathlib import Path
from typing import Optional
import numpy as np

from src.core import get_logger, settings
from src.core.types import ModelType
from src.core.exceptions import ModelLoadError, ModelInferenceError
from .base import BaseModel

logger = get_logger(__name__)


class VADModel(BaseModel):
    """
    Abstract base class for VAD models.

    VAD models detect speech segments in audio streams.
    """

    def __init__(
        self,
        name: str,
        version: str = "1.0",
        device: str = "cpu",
        threshold: float = 0.5,
        min_speech_ms: int = 250,
        min_silence_ms: int = 100,
    ):
        super().__init__(
            model_type=ModelType.VAD,
            name=name,
            version=version,
            device=device,
        )
        self.threshold = threshold
        self.min_speech_ms = min_speech_ms
        self.min_silence_ms = min_silence_ms

    @abstractmethod
    async def detect_speech(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> list[tuple[float, float]]:
        """
        Detect speech segments in audio.

        Args:
            audio: Audio samples as numpy array
            sample_rate: Audio sample rate

        Returns:
            List of (start_time, end_time) tuples in seconds
        """
        pass

    @abstractmethod
    async def is_speech(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> tuple[bool, float]:
        """
        Check if audio chunk contains speech.

        Args:
            audio: Audio samples as numpy array
            sample_rate: Audio sample rate

        Returns:
            Tuple of (is_speech, confidence)
        """
        pass


class SileroVAD(VADModel):
    """
    Silero VAD implementation.

    Uses the Silero VAD model for voice activity detection.
    Fallback when TEN VAD is not available.
    """

    def __init__(
        self,
        device: str = "cpu",
        threshold: float = 0.5,
        min_speech_ms: int = 250,
        min_silence_ms: int = 100,
    ):
        super().__init__(
            name="silero_vad",
            version="v4",
            device=device,
            threshold=threshold,
            min_speech_ms=min_speech_ms,
            min_silence_ms=min_silence_ms,
        )
        self._vad_iterator = None

    async def load(self) -> None:
        """Load Silero VAD model."""
        if self._loaded:
            return

        try:
            import torch

            logger.info("Loading Silero VAD model...")

            # Load model from torch hub
            self._model, utils = torch.hub.load(
                repo_or_dir='snakers4/silero-vad',
                model='silero_vad',
                force_reload=False,
                onnx=False,
            )

            # Move to device
            if self.device == "cuda" and torch.cuda.is_available():
                self._model = self._model.to("cuda")
            else:
                self.device = "cpu"

            # Get utility functions
            (
                self._get_speech_timestamps,
                self._save_audio,
                self._read_audio,
                self._VADIterator,
                self._collect_chunks,
            ) = utils

            # Create VAD iterator for streaming
            self._vad_iterator = self._VADIterator(
                self._model,
                threshold=self.threshold,
                sampling_rate=16000,
                min_silence_duration_ms=self.min_silence_ms,
                speech_pad_ms=30,
            )

            self._loaded = True
            self._memory_mb = 50.0  # Approximate

            logger.info(
                f"Silero VAD loaded successfully",
                extra={"device": self.device},
            )

        except Exception as e:
            logger.error(f"Failed to load Silero VAD: {e}")
            raise ModelLoadError("silero_vad", str(e))

    async def unload(self) -> None:
        """Unload Silero VAD model."""
        if not self._loaded:
            return

        import torch

        self._model = None
        self._vad_iterator = None

        if self.device == "cuda":
            torch.cuda.empty_cache()

        self._loaded = False
        logger.info("Silero VAD unloaded")

    async def infer(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> list[tuple[float, float]]:
        """Run VAD inference."""
        return await self.detect_speech(audio, sample_rate)

    async def detect_speech(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> list[tuple[float, float]]:
        """
        Detect speech segments in audio.

        Args:
            audio: Audio samples as numpy array (float32, -1 to 1)
            sample_rate: Audio sample rate

        Returns:
            List of (start_time, end_time) tuples in seconds
        """
        await self.ensure_loaded()

        try:
            import torch

            # Convert to tensor
            if isinstance(audio, np.ndarray):
                audio_tensor = torch.from_numpy(audio).float()
            else:
                audio_tensor = audio

            # Ensure 1D
            if audio_tensor.dim() > 1:
                audio_tensor = audio_tensor.squeeze()

            # Move to device
            if self.device == "cuda":
                audio_tensor = audio_tensor.cuda()

            # Get speech timestamps
            speech_timestamps = self._get_speech_timestamps(
                audio_tensor,
                self._model,
                sampling_rate=sample_rate,
                threshold=self.threshold,
                min_silence_duration_ms=self.min_silence_ms,
                min_speech_duration_ms=self.min_speech_ms,
            )

            # Convert to seconds
            segments = [
                (ts['start'] / sample_rate, ts['end'] / sample_rate)
                for ts in speech_timestamps
            ]

            return segments

        except Exception as e:
            logger.error(f"VAD inference failed: {e}")
            raise ModelInferenceError("silero_vad", str(e))

    async def is_speech(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> tuple[bool, float]:
        """
        Check if audio chunk contains speech.

        Uses streaming VAD iterator for real-time detection.
        Silero VAD requires exactly 512 samples at 16kHz (or 256 at 8kHz).

        Args:
            audio: Audio samples as numpy array
            sample_rate: Audio sample rate

        Returns:
            Tuple of (is_speech, confidence)
        """
        await self.ensure_loaded()

        try:
            import torch

            # Convert to tensor
            if isinstance(audio, np.ndarray):
                audio_tensor = torch.from_numpy(audio).float()
            else:
                audio_tensor = audio

            if audio_tensor.dim() > 1:
                audio_tensor = audio_tensor.squeeze()

            if self.device == "cuda":
                audio_tensor = audio_tensor.cuda()

            # Silero VAD requires exactly 512 samples at 16kHz, 256 at 8kHz
            chunk_size = 512 if sample_rate == 16000 else 256

            # If audio is smaller than required, pad it
            if audio_tensor.shape[0] < chunk_size:
                padding = torch.zeros(chunk_size - audio_tensor.shape[0], device=audio_tensor.device)
                audio_tensor = torch.cat([audio_tensor, padding])

            # Process in chunks and return max probability
            max_speech_prob = 0.0
            num_chunks = audio_tensor.shape[0] // chunk_size

            if num_chunks == 0:
                num_chunks = 1

            with torch.no_grad():
                for i in range(num_chunks):
                    start = i * chunk_size
                    end = start + chunk_size
                    chunk = audio_tensor[start:end]

                    if chunk.shape[0] == chunk_size:
                        speech_prob = self._model(chunk, sample_rate).item()
                        max_speech_prob = max(max_speech_prob, speech_prob)

            is_speech = max_speech_prob >= self.threshold

            return is_speech, max_speech_prob

        except Exception as e:
            logger.error(f"VAD speech check failed: {e}")
            raise ModelInferenceError("silero_vad", str(e))

    def reset_states(self) -> None:
        """Reset VAD iterator states for new stream."""
        if self._vad_iterator:
            self._vad_iterator.reset_states()


class TENVAD(VADModel):
    """
    TEN VAD implementation.

    High-performance VAD with 10-16ms latency.
    Primary VAD for production use.

    NOTE: TEN VAD requires separate installation.
    This is a placeholder for when the model is available.
    """

    def __init__(
        self,
        device: str = "cpu",
        threshold: float = 0.5,
    ):
        super().__init__(
            name="ten_vad",
            version="1.0",
            device=device,
            threshold=threshold,
            min_speech_ms=100,  # TEN VAD is faster
            min_silence_ms=50,
        )

    async def load(self) -> None:
        """Load TEN VAD model."""
        # TODO: Implement TEN VAD loading when available
        logger.warning("TEN VAD not yet implemented, falling back to Silero VAD")
        raise ModelLoadError("ten_vad", "TEN VAD not yet implemented")

    async def unload(self) -> None:
        """Unload TEN VAD model."""
        pass

    async def infer(self, *args, **kwargs):
        """Run inference."""
        return await self.detect_speech(*args, **kwargs)

    async def detect_speech(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> list[tuple[float, float]]:
        """Detect speech segments."""
        raise NotImplementedError("TEN VAD not yet implemented")

    async def is_speech(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> tuple[bool, float]:
        """Check if audio contains speech."""
        raise NotImplementedError("TEN VAD not yet implemented")
