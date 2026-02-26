"""
Noise Reduction Models

Audio noise reduction for in-vehicle environments.
Supports multiple backends: RNNoise (ONNX), noisereduce (spectral), and others.
"""

from abc import abstractmethod
from pathlib import Path
from typing import Optional, Literal
from dataclasses import dataclass
import numpy as np

from src.core import get_logger, settings
from src.core.types import ModelType
from src.core.exceptions import ModelLoadError, ModelInferenceError
from .base import BaseModel

logger = get_logger(__name__)


@dataclass
class NoiseReductionResult:
    """Result from noise reduction."""

    audio: np.ndarray
    sample_rate: int
    noise_reduced: bool
    snr_improvement_db: float  # Estimated SNR improvement
    inference_time_ms: float


class NoiseReductionModel(BaseModel):
    """
    Abstract base class for noise reduction models.

    Noise reduction is critical for in-vehicle environments where:
    - Engine noise (60-80 dB)
    - Road noise (70-80 dB)
    - Wind noise at speed (70-90 dB)

    Without noise reduction, VAD will have many false positives
    and ASR accuracy will degrade significantly.
    """

    def __init__(
        self,
        name: str,
        version: str = "1.0",
        device: str = "cpu",
        sample_rate: int = 16000,
    ):
        super().__init__(
            model_type=ModelType.NOISE_REDUCTION,
            name=name,
            version=version,
            device=device,
        )
        self.sample_rate = sample_rate

    @abstractmethod
    async def reduce_noise(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """
        Reduce noise from audio.

        Args:
            audio: Audio samples as numpy array (float32, -1 to 1)
            sample_rate: Audio sample rate

        Returns:
            NoiseReductionResult with cleaned audio
        """
        pass

    # ------ Shared helpers (used by all backends) ------

    def _resample(
        self,
        audio: np.ndarray,
        orig_sr: int,
        target_sr: int,
    ) -> np.ndarray:
        """Resample audio to target sample rate."""
        import scipy.signal as signal

        gcd = np.gcd(orig_sr, target_sr)
        up = target_sr // gcd
        down = orig_sr // gcd

        return signal.resample_poly(audio, up, down).astype(np.float32)

    def _estimate_snr_improvement(
        self,
        original: np.ndarray,
        cleaned: np.ndarray,
    ) -> float:
        """Estimate SNR improvement in dB."""
        original_energy = np.sum(original ** 2) + 1e-10
        diff_energy = np.sum((original - cleaned) ** 2) + 1e-10

        snr_improvement = 10 * np.log10(original_energy / diff_energy)

        return float(np.clip(snr_improvement, 0, 30))


class RNNoiseONNX(NoiseReductionModel):
    """
    RNNoise implementation using ONNX Runtime.

    RNNoise is a recurrent neural network for noise suppression.
    - Native sample rate: 48kHz
    - Frame size: 480 samples (10ms at 48kHz)
    - Model size: ~60KB
    - Latency: 10-20ms

    This implementation uses an ONNX-exported version of RNNoise
    for cross-platform compatibility.
    """

    # RNNoise operates at 48kHz
    NATIVE_SAMPLE_RATE = 48000
    FRAME_SIZE = 480  # 10ms at 48kHz

    def __init__(
        self,
        model_path: Optional[Path] = None,
        device: str = "cpu",
    ):
        super().__init__(
            name="rnnoise_onnx",
            version="1.0",
            device=device,
            sample_rate=48000,
        )
        self.model_path = model_path or (settings.models_dir / "rnnoise" / "rnnoise.onnx")
        self._session = None
        self._state = None

    async def load(self) -> None:
        """Load RNNoise ONNX model."""
        if self._loaded:
            return

        try:
            import onnxruntime as ort

            logger.info(f"Loading RNNoise ONNX model from {self.model_path}")

            # Check if model exists
            if not self.model_path.exists():
                raise ModelLoadError(
                    "rnnoise_onnx",
                    f"Model not found at {self.model_path}. "
                    "Please download RNNoise ONNX model or use SpectralNoiseReduction fallback."
                )

            # Configure session options
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            sess_options.intra_op_num_threads = 2

            # Select provider
            providers = ['CPUExecutionProvider']
            if self.device == "cuda":
                providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']

            self._session = ort.InferenceSession(
                str(self.model_path),
                sess_options=sess_options,
                providers=providers,
            )

            # Initialize RNN state (GRU hidden state)
            # RNNoise typically has 24 GRU units
            self._state = np.zeros((1, 24), dtype=np.float32)

            self._loaded = True
            self._memory_mb = 1.0  # ~60KB model + state

            logger.info(
                f"RNNoise ONNX loaded successfully",
                extra={"device": self.device},
            )

        except Exception as e:
            logger.error(f"Failed to load RNNoise ONNX: {e}")
            raise ModelLoadError("rnnoise_onnx", str(e))

    async def unload(self) -> None:
        """Unload RNNoise ONNX model."""
        if not self._loaded:
            return

        self._session = None
        self._state = None
        self._loaded = False

        logger.info("RNNoise ONNX unloaded")

    async def infer(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """Run noise reduction inference."""
        return await self.reduce_noise(audio, sample_rate)

    async def reduce_noise(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """
        Reduce noise using RNNoise ONNX model.

        Args:
            audio: Audio samples (float32, -1 to 1)
            sample_rate: Input sample rate (will resample if needed)

        Returns:
            NoiseReductionResult with cleaned audio at original sample rate
        """
        await self.ensure_loaded()

        import time

        start_time = time.perf_counter()

        try:
            # Resample to 48kHz if needed
            if sample_rate != self.NATIVE_SAMPLE_RATE:
                audio_48k = self._resample(audio, sample_rate, self.NATIVE_SAMPLE_RATE)
            else:
                audio_48k = audio

            # Process frame by frame
            num_frames = len(audio_48k) // self.FRAME_SIZE
            output_frames = []

            for i in range(num_frames):
                frame = audio_48k[i * self.FRAME_SIZE:(i + 1) * self.FRAME_SIZE]

                # Prepare input
                frame_input = frame.reshape(1, self.FRAME_SIZE).astype(np.float32)

                # Run inference
                outputs = self._session.run(
                    None,
                    {
                        "input": frame_input,
                        "state": self._state,
                    }
                )

                # Update state and collect output
                cleaned_frame, self._state = outputs[0], outputs[1]
                output_frames.append(cleaned_frame.flatten())

            # Handle remaining samples (pad if needed)
            remaining = len(audio_48k) % self.FRAME_SIZE
            if remaining > 0:
                # Pad last frame
                last_frame = np.zeros(self.FRAME_SIZE, dtype=np.float32)
                last_frame[:remaining] = audio_48k[-remaining:]

                frame_input = last_frame.reshape(1, self.FRAME_SIZE).astype(np.float32)
                outputs = self._session.run(
                    None,
                    {"input": frame_input, "state": self._state}
                )
                cleaned_frame, self._state = outputs[0], outputs[1]
                output_frames.append(cleaned_frame.flatten()[:remaining])

            # Concatenate all frames
            cleaned_audio_48k = np.concatenate(output_frames) if output_frames else audio_48k

            # Resample back to original rate
            if sample_rate != self.NATIVE_SAMPLE_RATE:
                cleaned_audio = self._resample(cleaned_audio_48k, self.NATIVE_SAMPLE_RATE, sample_rate)
            else:
                cleaned_audio = cleaned_audio_48k

            # Ensure same length as input
            if len(cleaned_audio) > len(audio):
                cleaned_audio = cleaned_audio[:len(audio)]
            elif len(cleaned_audio) < len(audio):
                cleaned_audio = np.pad(cleaned_audio, (0, len(audio) - len(cleaned_audio)))

            inference_time = (time.perf_counter() - start_time) * 1000

            # Estimate SNR improvement (rough estimate based on energy reduction)
            snr_improvement = self._estimate_snr_improvement(audio, cleaned_audio)

            return NoiseReductionResult(
                audio=cleaned_audio,
                sample_rate=sample_rate,
                noise_reduced=True,
                snr_improvement_db=snr_improvement,
                inference_time_ms=inference_time,
            )

        except Exception as e:
            logger.error(f"RNNoise inference failed: {e}")
            raise ModelInferenceError("rnnoise_onnx", str(e))

    def reset_state(self) -> None:
        """Reset RNN state for new audio stream."""
        if self._state is not None:
            self._state = np.zeros_like(self._state)


class SpectralNoiseReduction(NoiseReductionModel):
    """
    Spectral noise reduction using noisereduce library.

    This is a Python-native fallback when RNNoise ONNX is not available.
    Uses spectral gating technique which is effective for stationary noise.

    Pros:
    - Pure Python, works everywhere
    - No external model files needed
    - Good for stationary noise (engine, AC)

    Cons:
    - Higher latency than RNNoise (~50-100ms)
    - Less effective for non-stationary noise
    - May introduce artifacts on speech
    """

    def __init__(
        self,
        device: str = "cpu",
        stationary: bool = True,
        prop_decrease: float = 0.75,
    ):
        """
        Initialize spectral noise reduction.

        Args:
            device: Computation device (cpu only for this model)
            stationary: Whether to assume stationary noise
            prop_decrease: Proportion to decrease noise by (0.0 to 1.0)
        """
        super().__init__(
            name="spectral_nr",
            version="noisereduce",
            device="cpu",  # noisereduce is CPU-only
            sample_rate=16000,
        )
        self.stationary = stationary
        self.prop_decrease = prop_decrease
        self._nr_module = None

    async def load(self) -> None:
        """Load noisereduce module."""
        if self._loaded:
            return

        try:
            import noisereduce as nr

            self._nr_module = nr
            self._loaded = True
            self._memory_mb = 10.0  # Approximate

            logger.info(
                f"Spectral noise reduction loaded",
                extra={
                    "stationary": self.stationary,
                    "prop_decrease": self.prop_decrease,
                },
            )

        except ImportError as e:
            logger.error(f"noisereduce not installed: {e}")
            raise ModelLoadError(
                "spectral_nr",
                "noisereduce package not installed. Run: pip install noisereduce"
            )

    async def unload(self) -> None:
        """Unload noisereduce module."""
        if not self._loaded:
            return

        self._nr_module = None
        self._loaded = False

        logger.info("Spectral noise reduction unloaded")

    async def infer(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """Run noise reduction inference."""
        return await self.reduce_noise(audio, sample_rate)

    async def reduce_noise(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """
        Reduce noise using spectral gating.

        Args:
            audio: Audio samples (float32, -1 to 1)
            sample_rate: Audio sample rate

        Returns:
            NoiseReductionResult with cleaned audio
        """
        await self.ensure_loaded()

        import time

        start_time = time.perf_counter()

        try:
            # Ensure float32
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)

            # Apply noise reduction
            cleaned_audio = self._nr_module.reduce_noise(
                y=audio,
                sr=sample_rate,
                stationary=self.stationary,
                prop_decrease=self.prop_decrease,
                n_fft=512,  # Smaller FFT for lower latency
                hop_length=128,
                win_length=256,
            )

            inference_time = (time.perf_counter() - start_time) * 1000

            # Estimate SNR improvement
            snr_improvement = self._estimate_snr_improvement(audio, cleaned_audio)

            return NoiseReductionResult(
                audio=cleaned_audio.astype(np.float32),
                sample_rate=sample_rate,
                noise_reduced=True,
                snr_improvement_db=snr_improvement,
                inference_time_ms=inference_time,
            )

        except Exception as e:
            logger.error(f"Spectral noise reduction failed: {e}")
            raise ModelInferenceError("spectral_nr", str(e))


class AdaptiveNoiseReduction(NoiseReductionModel):
    """
    Adaptive noise reduction that combines multiple techniques.

    Uses a hybrid approach:
    1. High-pass filter to remove low-frequency rumble (engine, road)
    2. Spectral subtraction for stationary noise
    3. Optional: Wiener filtering for remaining noise

    This is optimized for in-vehicle environments with:
    - Low-frequency engine/road noise
    - Mid-frequency wind noise
    - Preservation of speech frequencies (300Hz - 3400Hz)
    """

    def __init__(
        self,
        device: str = "cpu",
        highpass_freq: int = 80,
        aggressive: bool = False,
    ):
        """
        Initialize adaptive noise reduction.

        Args:
            device: Computation device
            highpass_freq: High-pass filter cutoff frequency (Hz)
            aggressive: Use more aggressive noise reduction
        """
        super().__init__(
            name="adaptive_nr",
            version="1.0",
            device="cpu",
            sample_rate=16000,
        )
        self.highpass_freq = highpass_freq
        self.aggressive = aggressive
        self._noise_profile = None

    async def load(self) -> None:
        """Load adaptive noise reduction."""
        if self._loaded:
            return

        try:
            import scipy.signal

            self._scipy_signal = scipy.signal
            self._loaded = True
            self._memory_mb = 5.0

            logger.info(
                f"Adaptive noise reduction loaded",
                extra={
                    "highpass_freq": self.highpass_freq,
                    "aggressive": self.aggressive,
                },
            )

        except ImportError as e:
            raise ModelLoadError("adaptive_nr", f"scipy not installed: {e}")

    async def unload(self) -> None:
        """Unload adaptive noise reduction."""
        if not self._loaded:
            return

        self._scipy_signal = None
        self._noise_profile = None
        self._loaded = False

        logger.info("Adaptive noise reduction unloaded")

    async def infer(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """Run noise reduction inference."""
        return await self.reduce_noise(audio, sample_rate)

    async def reduce_noise(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """
        Reduce noise using adaptive techniques.

        Args:
            audio: Audio samples (float32, -1 to 1)
            sample_rate: Audio sample rate

        Returns:
            NoiseReductionResult with cleaned audio
        """
        await self.ensure_loaded()

        import time

        start_time = time.perf_counter()

        try:
            # Ensure float32
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)

            cleaned = audio.copy()

            # Step 1: High-pass filter to remove low-frequency rumble
            cleaned = self._apply_highpass(cleaned, sample_rate)

            # Step 2: Spectral subtraction
            cleaned = self._spectral_subtraction(cleaned, sample_rate)

            # Step 3: Soft limiter to prevent clipping
            cleaned = np.tanh(cleaned * 0.9) / 0.9

            inference_time = (time.perf_counter() - start_time) * 1000

            # Estimate SNR improvement
            snr_improvement = self._estimate_snr_improvement(audio, cleaned)

            return NoiseReductionResult(
                audio=cleaned,
                sample_rate=sample_rate,
                noise_reduced=True,
                snr_improvement_db=snr_improvement,
                inference_time_ms=inference_time,
            )

        except Exception as e:
            logger.error(f"Adaptive noise reduction failed: {e}")
            raise ModelInferenceError("adaptive_nr", str(e))

    def _apply_highpass(
        self,
        audio: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """Apply high-pass filter to remove low-frequency noise."""
        nyquist = sample_rate / 2
        normalized_cutoff = self.highpass_freq / nyquist

        # Design Butterworth high-pass filter
        b, a = self._scipy_signal.butter(
            4,  # 4th order
            normalized_cutoff,
            btype='high',
            analog=False,
        )

        # Apply filter (forward-backward to avoid phase shift)
        filtered = self._scipy_signal.filtfilt(b, a, audio)

        return filtered.astype(np.float32)

    def _spectral_subtraction(
        self,
        audio: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """Apply spectral subtraction for noise reduction."""
        # Parameters
        frame_size = 512
        hop_size = 128

        # STFT
        f, t, stft = self._scipy_signal.stft(
            audio,
            fs=sample_rate,
            window='hann',
            nperseg=frame_size,
            noverlap=frame_size - hop_size,
        )

        magnitude = np.abs(stft)
        phase = np.angle(stft)

        # Estimate noise from first few frames (assumed to be noise-only)
        noise_frames = min(5, magnitude.shape[1])
        noise_estimate = np.mean(magnitude[:, :noise_frames], axis=1, keepdims=True)

        # Spectral subtraction
        alpha = 2.0 if self.aggressive else 1.5  # Over-subtraction factor
        beta = 0.01  # Spectral floor

        subtracted = magnitude - alpha * noise_estimate
        subtracted = np.maximum(subtracted, beta * magnitude)

        # Reconstruct
        stft_cleaned = subtracted * np.exp(1j * phase)

        _, cleaned = self._scipy_signal.istft(
            stft_cleaned,
            fs=sample_rate,
            window='hann',
            nperseg=frame_size,
            noverlap=frame_size - hop_size,
        )

        # Match original length
        if len(cleaned) > len(audio):
            cleaned = cleaned[:len(audio)]
        elif len(cleaned) < len(audio):
            cleaned = np.pad(cleaned, (0, len(audio) - len(cleaned)))

        return cleaned.astype(np.float32)

    def update_noise_profile(self, noise_audio: np.ndarray) -> None:
        """
        Update noise profile from a known noise sample.

        Call this with audio that contains only background noise
        (e.g., first few seconds before conversation starts).
        """
        self._noise_profile = np.abs(np.fft.rfft(noise_audio))
        logger.debug("Noise profile updated")


class DeepFilterNetBackend(NoiseReductionModel):
    """
    DeepFilterNet3 noise reduction backend.

    State-of-the-art deep learning speech enhancement that handles
    non-stationary noise (vehicle engine, road, wind) far better than
    spectral gating or simple adaptive methods.

    Native sample rate: 48kHz — input at 16kHz is upsampled, processed,
    and downsampled back automatically.

    CPU-only inference (~50-100ms per chunk). No GPU required.
    """

    NATIVE_SAMPLE_RATE = 48000

    def __init__(self, device: str = "cpu"):
        super().__init__(
            name="deepfilternet3",
            version="0.5",
            device="cpu",  # DeepFilterNet3 runs on CPU only
            sample_rate=48000,
        )
        self._df_model = None
        self._df_state = None

    async def load(self) -> None:
        """Load DeepFilterNet3 model."""
        if self._loaded:
            return

        try:
            from df.enhance import init_df

            logger.info("Loading DeepFilterNet3 model...")
            self._df_model, self._df_state, _ = init_df()
            self._loaded = True
            self._memory_mb = 50.0

            logger.info("DeepFilterNet3 loaded successfully")

        except Exception as e:
            logger.error(f"Failed to load DeepFilterNet3: {e}")
            raise ModelLoadError("deepfilternet3", str(e))

    async def unload(self) -> None:
        """Unload DeepFilterNet3 model."""
        if not self._loaded:
            return

        self._df_model = None
        self._df_state = None
        self._loaded = False
        logger.info("DeepFilterNet3 unloaded")

    async def infer(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """Run noise reduction inference."""
        return await self.reduce_noise(audio, sample_rate)

    async def reduce_noise(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> NoiseReductionResult:
        """
        Reduce noise using DeepFilterNet3.

        Args:
            audio: Audio samples (float32, -1 to 1)
            sample_rate: Input sample rate (will resample to 48kHz internally)

        Returns:
            NoiseReductionResult with cleaned audio at original sample rate
        """
        await self.ensure_loaded()

        import time
        import torch
        from df.enhance import enhance

        start_time = time.perf_counter()

        try:
            # Ensure float32
            if audio.dtype != np.float32:
                audio = audio.astype(np.float32)

            # Resample to 48kHz if needed
            if sample_rate != self.NATIVE_SAMPLE_RATE:
                audio_48k = self._resample(audio, sample_rate, self.NATIVE_SAMPLE_RATE)
            else:
                audio_48k = audio

            # DeepFilterNet expects torch tensor [C, T] (channels x samples)
            audio_tensor = torch.from_numpy(audio_48k).unsqueeze(0).float()

            # Run enhancement
            enhanced_tensor = enhance(self._df_model, self._df_state, audio_tensor)
            enhanced_48k = enhanced_tensor.squeeze(0).numpy()

            # Resample back to original rate
            if sample_rate != self.NATIVE_SAMPLE_RATE:
                cleaned_audio = self._resample(enhanced_48k, self.NATIVE_SAMPLE_RATE, sample_rate)
            else:
                cleaned_audio = enhanced_48k

            # Match original length exactly
            if len(cleaned_audio) > len(audio):
                cleaned_audio = cleaned_audio[:len(audio)]
            elif len(cleaned_audio) < len(audio):
                cleaned_audio = np.pad(cleaned_audio, (0, len(audio) - len(cleaned_audio)))

            inference_time = (time.perf_counter() - start_time) * 1000
            snr_improvement = self._estimate_snr_improvement(audio, cleaned_audio)

            return NoiseReductionResult(
                audio=cleaned_audio.astype(np.float32),
                sample_rate=sample_rate,
                noise_reduced=True,
                snr_improvement_db=snr_improvement,
                inference_time_ms=inference_time,
            )

        except Exception as e:
            logger.error(f"DeepFilterNet3 inference failed: {e}")
            raise ModelInferenceError("deepfilternet3", str(e))


def create_noise_reduction(
    backend: Literal["auto", "rnnoise", "spectral", "adaptive", "deepfilternet"] = "auto",
    device: str = "cpu",
) -> NoiseReductionModel:
    """
    Factory function to create appropriate noise reduction model.

    Args:
        backend: Which backend to use
            - "auto": Try DeepFilterNet3, then RNNoise, then spectral
            - "deepfilternet": Use DeepFilterNet3 (best quality)
            - "rnnoise": Use RNNoise ONNX (requires model file)
            - "spectral": Use noisereduce library
            - "adaptive": Use custom adaptive algorithm
        device: Computation device

    Returns:
        Configured NoiseReductionModel instance
    """
    if backend == "deepfilternet":
        return DeepFilterNetBackend(device=device)

    elif backend == "rnnoise":
        return RNNoiseONNX(device=device)

    elif backend == "spectral":
        return SpectralNoiseReduction(device=device)

    elif backend == "adaptive":
        return AdaptiveNoiseReduction(device=device)

    elif backend == "auto":
        # Priority: DeepFilterNet3 > RNNoise > Spectral (non-stationary)
        try:
            from df.enhance import init_df  # noqa: F401
            logger.info("Auto-selected DeepFilterNet3 backend")
            return DeepFilterNetBackend(device=device)
        except ImportError:
            pass

        rnnoise_path = settings.models_dir / "rnnoise" / "rnnoise.onnx"
        if rnnoise_path.exists():
            logger.info("Auto-selected RNNoise ONNX backend")
            return RNNoiseONNX(model_path=rnnoise_path, device=device)

        logger.info("Using spectral backend (non-stationary mode)")
        return SpectralNoiseReduction(device=device, stationary=False)

    else:
        raise ValueError(f"Unknown noise reduction backend: {backend}")
