"""
Speaker Encoder Models

Speaker embedding models for RVFM (Real-time Voice Fingerprint Matching).
"""

import asyncio
from abc import abstractmethod
from pathlib import Path
from typing import Optional
import numpy as np

from src.core import get_logger, settings
from src.core.types import ModelType
from src.core.exceptions import ModelLoadError, ModelInferenceError
from .base import BaseModel

logger = get_logger(__name__)


class SpeakerEncoder(BaseModel):
    """
    Abstract base class for speaker encoder models.

    Speaker encoders extract voice embeddings from audio
    for speaker identification.
    """

    def __init__(
        self,
        name: str,
        version: str = "1.0",
        device: str = "cuda",
        embedding_dim: int = 192,
    ):
        super().__init__(
            model_type=ModelType.SPEAKER_ENCODER,
            name=name,
            version=version,
            device=device,
        )
        self.embedding_dim = embedding_dim

    @abstractmethod
    async def extract_embedding(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> np.ndarray:
        """
        Extract speaker embedding from audio.

        Args:
            audio: Audio samples as numpy array
            sample_rate: Audio sample rate

        Returns:
            Speaker embedding as numpy array
        """
        pass

    @abstractmethod
    async def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray,
    ) -> float:
        """
        Compute similarity between two embeddings.

        Args:
            embedding1: First embedding
            embedding2: Second embedding

        Returns:
            Similarity score (0.0 to 1.0)
        """
        pass


class ECAPASpeakerEncoder(SpeakerEncoder):
    """
    ECAPA-TDNN Speaker Encoder using SpeechBrain.

    Extracts 192-dimensional speaker embeddings for RVFM.
    Achieves 30-50ms inference time for real-time matching.
    """

    def __init__(
        self,
        device: str = "cuda",
        embedding_dim: int = 192,
    ):
        super().__init__(
            name="ecapa_tdnn",
            version="speechbrain",
            device=device,
            embedding_dim=embedding_dim,
        )
        self._verification = None

    async def load(self) -> None:
        """Load ECAPA-TDNN model from SpeechBrain."""
        if self._loaded:
            return

        try:
            from speechbrain.inference import SpeakerRecognition
            import torch

            logger.info("Loading ECAPA-TDNN speaker encoder...")

            # Check CUDA availability
            if self.device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA not available, falling back to CPU")
                self.device = "cpu"

            # Load pre-trained model from SpeechBrain
            self._verification = SpeakerRecognition.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb",
                savedir=str(settings.models_dir / "ecapa_tdnn"),
                run_opts={"device": self.device},
            )

            self._model = self._verification
            self._loaded = True
            self._memory_mb = 100.0  # Approximate

            logger.info(
                f"ECAPA-TDNN loaded successfully",
                extra={
                    "device": self.device,
                    "embedding_dim": self.embedding_dim,
                },
            )

        except Exception as e:
            logger.error(f"Failed to load ECAPA-TDNN: {e}")
            raise ModelLoadError("ecapa_tdnn", str(e))

    async def unload(self) -> None:
        """Unload ECAPA-TDNN model."""
        if not self._loaded:
            return

        import torch

        self._model = None
        self._verification = None

        if self.device == "cuda":
            torch.cuda.empty_cache()

        self._loaded = False
        logger.info("ECAPA-TDNN unloaded")

    async def infer(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> np.ndarray:
        """Run speaker embedding extraction."""
        return await self.extract_embedding(audio, sample_rate)

    async def extract_embedding(
        self,
        audio: np.ndarray,
        sample_rate: int = 16000,
    ) -> np.ndarray:
        """
        Extract speaker embedding from audio.

        Args:
            audio: Audio samples as numpy array (float32, -1 to 1)
            sample_rate: Audio sample rate

        Returns:
            192-dimensional speaker embedding
        """
        await self.ensure_loaded()

        import time
        import torch

        start_time = time.perf_counter()

        try:
            # Convert to tensor
            if isinstance(audio, np.ndarray):
                audio_tensor = torch.from_numpy(audio).float()
            else:
                audio_tensor = audio

            # Ensure correct shape (batch, samples)
            if audio_tensor.dim() == 1:
                audio_tensor = audio_tensor.unsqueeze(0)

            # Resample if needed
            if sample_rate != 16000:
                import torchaudio
                audio_tensor = torchaudio.functional.resample(
                    audio_tensor,
                    orig_freq=sample_rate,
                    new_freq=16000,
                )

            # Move to device
            if self.device == "cuda":
                audio_tensor = audio_tensor.cuda()

            # Extract embedding (CPU-bound — run in thread to avoid blocking event loop)
            verification = self._verification

            def _encode_sync():
                with torch.no_grad():
                    return verification.encode_batch(audio_tensor)

            embedding = await asyncio.to_thread(_encode_sync)

            # Convert to numpy and flatten
            embedding_np = embedding.squeeze().cpu().numpy()

            inference_time = (time.perf_counter() - start_time) * 1000

            logger.debug(
                f"Embedding extracted",
                extra={
                    "embedding_dim": len(embedding_np),
                    "inference_ms": inference_time,
                },
            )

            return embedding_np

        except Exception as e:
            logger.error(f"Embedding extraction failed: {e}")
            raise ModelInferenceError("ecapa_tdnn", str(e))

    async def compute_similarity(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray,
    ) -> float:
        """
        Compute cosine similarity between two embeddings.

        Args:
            embedding1: First speaker embedding
            embedding2: Second speaker embedding

        Returns:
            Cosine similarity (0.0 to 1.0, higher = more similar)
        """
        # Compute cosine similarity
        dot_product = np.dot(embedding1, embedding2)
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = dot_product / (norm1 * norm2)

        # Convert from [-1, 1] to [0, 1] range
        similarity = (similarity + 1) / 2

        return float(similarity)

    async def verify_speaker(
        self,
        audio1: np.ndarray,
        audio2: np.ndarray,
        threshold: float = 0.75,
    ) -> tuple[bool, float]:
        """
        Verify if two audio samples are from the same speaker.

        Args:
            audio1: First audio sample
            audio2: Second audio sample
            threshold: Similarity threshold for verification

        Returns:
            Tuple of (is_same_speaker, similarity_score)
        """
        await self.ensure_loaded()

        try:
            import torch

            # Convert to tensors
            if isinstance(audio1, np.ndarray):
                audio1 = torch.from_numpy(audio1).float()
            if isinstance(audio2, np.ndarray):
                audio2 = torch.from_numpy(audio2).float()

            # Use SpeechBrain's built-in verification
            score, prediction = self._verification.verify_batch(
                audio1.unsqueeze(0),
                audio2.unsqueeze(0),
            )

            similarity = score.item()
            is_same = similarity >= threshold

            return is_same, similarity

        except Exception as e:
            logger.error(f"Speaker verification failed: {e}")
            raise ModelInferenceError("ecapa_tdnn", str(e))

    async def match_speaker(
        self,
        audio: np.ndarray,
        reference_embeddings: dict[str, np.ndarray],
        threshold: float = 0.75,
    ) -> tuple[Optional[str], float]:
        """
        Match audio against multiple reference embeddings.

        This is the core RVFM matching function.

        Args:
            audio: Audio sample to match
            reference_embeddings: Dict of speaker_id -> embedding
            threshold: Minimum similarity threshold

        Returns:
            Tuple of (matched_speaker_id, similarity_score)
            Returns (None, 0.0) if no match above threshold
        """
        if not reference_embeddings:
            return None, 0.0

        # Extract embedding from audio
        query_embedding = await self.extract_embedding(audio)

        best_match_id = None
        best_similarity = 0.0

        # Compare against all reference embeddings
        for speaker_id, ref_embedding in reference_embeddings.items():
            similarity = await self.compute_similarity(query_embedding, ref_embedding)

            if similarity > best_similarity:
                best_similarity = similarity
                best_match_id = speaker_id

        if best_similarity >= threshold:
            logger.debug(
                f"Speaker matched",
                extra={
                    "speaker_id": best_match_id,
                    "similarity": best_similarity,
                },
            )
            return best_match_id, best_similarity

        return None, best_similarity
