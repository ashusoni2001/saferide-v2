"""
SafeRide V2 ML Models

Unified interfaces for all ML models used in the pipeline.
"""

from .base import BaseModel, ModelManager
from .vad import VADModel, SileroVAD
from .asr import ASRModel, WhisperASR
from .speaker_encoder import SpeakerEncoder, ECAPASpeakerEncoder
from .classifier import ThreatClassifier, HingBERTClassifier
from .llama_classifier import LlamaClassifier
from .noise_reduction import (
    NoiseReductionModel,
    RNNoiseONNX,
    SpectralNoiseReduction,
    AdaptiveNoiseReduction,
    DeepFilterNetBackend,
    create_noise_reduction,
)

__all__ = [
    # Base
    "BaseModel",
    "ModelManager",
    # Noise Reduction
    "NoiseReductionModel",
    "RNNoiseONNX",
    "SpectralNoiseReduction",
    "AdaptiveNoiseReduction",
    "DeepFilterNetBackend",
    "create_noise_reduction",
    # VAD
    "VADModel",
    "SileroVAD",
    # ASR
    "ASRModel",
    "WhisperASR",
    # Speaker Encoder
    "SpeakerEncoder",
    "ECAPASpeakerEncoder",
    # Classifier
    "ThreatClassifier",
    "HingBERTClassifier",
    "LlamaClassifier",
]
