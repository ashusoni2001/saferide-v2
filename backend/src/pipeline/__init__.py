"""
SafeRide V2 Audio Processing Pipeline

Async event-driven pipeline for real-time audio processing.

Architecture:
```
Audio Input → NoiseReduction → VAD → [ASR | RVFM] → Aggregator → Classifier → Output
```

Features:
- Noise reduction for in-vehicle environments (engine, road, wind noise)
- Parallel processing for ASR and RVFM (speaker identification)
- Sub-2-second end-to-end latency (~950ms typical)
- Streaming support with chunked audio
- Threat detection and alert triggering

Latency Budget:
- Noise Reduction: ~15ms
- VAD: ~13ms
- RVFM: ~40ms  (parallel with ASR)
- ASR: ~800ms  (parallel with RVFM)
- Classifier: ~75ms
"""

from .base import PipelineStage, AudioChunk, PipelineEvent
from .stages import (
    NoiseReductionStage,
    VADStage,
    ASRStage,
    RVFMStage,
    ClassificationStage,
    AggregatorStage,
)
from .orchestrator import PipelineOrchestrator, PipelineMetrics, create_pipeline

__all__ = [
    # Base
    "PipelineStage",
    "AudioChunk",
    "PipelineEvent",
    # Stages
    "NoiseReductionStage",
    "VADStage",
    "ASRStage",
    "RVFMStage",
    "ClassificationStage",
    "AggregatorStage",
    # Orchestrator
    "PipelineOrchestrator",
    "PipelineMetrics",
    "create_pipeline",
]
