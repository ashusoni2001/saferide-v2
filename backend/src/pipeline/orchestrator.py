"""
Pipeline Orchestrator

Manages the complete audio processing pipeline with async event-driven architecture.
"""

import asyncio
from typing import Callable, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

from src.core import get_logger, settings
from src.core.types import (
    EventType,
    PipelineEvent,
    AudioChunkData,
    ThreatAssessment,
    TranscriptSegment,
    SpeakerRole,
)
from src.core.exceptions import PipelineError
from .base import PipelineStage
from .stages import (
    NoiseReductionStage,
    VADStage,
    MusicFilterStage,
    ASRStage,
    RVFMStage,
    ClassificationStage,
    AggregatorStage,
)

logger = get_logger(__name__)


@dataclass
class PipelineMetrics:
    """Metrics for pipeline performance monitoring."""

    total_chunks_processed: int = 0
    total_speech_segments: int = 0
    total_transcripts: int = 0
    total_threats_detected: int = 0
    avg_latency_ms: float = 0.0
    max_latency_ms: float = 0.0
    started_at: Optional[datetime] = None
    last_event_at: Optional[datetime] = None

    def update_latency(self, latency_ms: float) -> None:
        """Update latency metrics."""
        if self.avg_latency_ms == 0:
            self.avg_latency_ms = latency_ms
        else:
            # Running average
            self.avg_latency_ms = (self.avg_latency_ms * 0.9) + (latency_ms * 0.1)

        if latency_ms > self.max_latency_ms:
            self.max_latency_ms = latency_ms


class PipelineOrchestrator:
    """
    Orchestrates the complete audio processing pipeline.

    Pipeline Architecture:
    ```
    Audio Input
        │
        ▼
    ┌───────────────┐
    │ NOISE REDUCE  │ ─── Remove background noise (engine, road, wind)
    └───────┬───────┘
            │
            ▼
    ┌─────────────┐
    │     VAD     │ ─── Speech Detection
    └──────┬──────┘
           │
           ▼
    ┌──────────────┐
    │ MUSIC FILTER │ ─── Reject music segments (optional)
    └──────┬───────┘
           │ SPEECH_END
           │
    ┌──────┴──────┐
    │    SPLIT    │ ─── Parallel Processing
    └┬───────────┬┘
     │           │
     ▼           ▼
    ┌─────┐   ┌──────┐
    │ ASR │   │ RVFM │ ─── Transcription + Speaker ID
    └──┬──┘   └──┬───┘
       │         │
       ▼         ▼
    ┌─────────────────┐
    │   AGGREGATOR    │ ─── Combine Results
    └────────┬────────┘
             │
             ▼
    ┌──────────────┐
    │  CLASSIFIER  │ ─── Threat Detection
    └───────┬──────┘
            │
            ▼
       Output Events

    Latency Budget:
    - Noise Reduction: ~15ms
    - VAD: ~13ms
    - Music Filter: ~15ms
    - RVFM: ~40ms  ┐
    - ASR: ~800ms  ├─ Parallel
    - Classifier: ~75ms
    ─────────────────────
    Total: ~965ms (vs 10-22s in v1)
    ```
    """

    def __init__(
        self,
        on_transcript: Optional[Callable[[TranscriptSegment], Any]] = None,
        on_threat: Optional[Callable[[ThreatAssessment], Any]] = None,
        on_error: Optional[Callable[[Exception], Any]] = None,
        enable_noise_reduction: bool = True,
        noise_reduction_backend: str = "auto",
    ):
        """
        Initialize pipeline orchestrator.

        Args:
            on_transcript: Callback for transcript events
            on_threat: Callback for threat events
            on_error: Callback for error events
            enable_noise_reduction: Whether to enable noise reduction stage
            noise_reduction_backend: Backend for noise reduction
                                    ("auto", "rnnoise", "spectral", "adaptive")
        """
        self.on_transcript = on_transcript
        self.on_threat = on_threat
        self.on_error = on_error
        self._enable_noise_reduction = enable_noise_reduction

        # Pipeline stages
        self.noise_reduction_stage = NoiseReductionStage(
            backend=noise_reduction_backend
        ) if enable_noise_reduction else None
        self.vad_stage = VADStage()
        self.music_filter_stage = MusicFilterStage() if settings.enable_music_filter else None
        self.asr_stage = ASRStage()
        self.rvfm_stage = RVFMStage()
        self.aggregator_stage = AggregatorStage()
        self.classifier_stage = ClassificationStage()

        # State
        self._running = False
        self._input_queue: asyncio.Queue[PipelineEvent] = asyncio.Queue(
            maxsize=settings.pipeline_max_queue_size
        )
        self._output_queue: asyncio.Queue[PipelineEvent] = asyncio.Queue()
        self._tasks: list[asyncio.Task] = []
        self._metrics = PipelineMetrics()

    @property
    def metrics(self) -> PipelineMetrics:
        """Get current pipeline metrics."""
        return self._metrics

    @property
    def is_running(self) -> bool:
        """Check if pipeline is running."""
        return self._running

    async def initialize(self) -> None:
        """Initialize all pipeline stages and load models."""
        logger.info("Initializing pipeline...")

        try:
            # Build list of stages to initialize
            init_tasks = [
                self.vad_stage.initialize(),
                self.asr_stage.initialize(),
                self.rvfm_stage.initialize(),
                self.classifier_stage.initialize(),
            ]

            # Add noise reduction if enabled
            if self._enable_noise_reduction and self.noise_reduction_stage:
                init_tasks.insert(0, self.noise_reduction_stage.initialize())

            # Add music filter if enabled
            if settings.enable_music_filter and self.music_filter_stage:
                init_tasks.append(self.music_filter_stage.initialize())

            # Initialize all stages (loads models)
            await asyncio.gather(*init_tasks)

            # Wire up the pipeline
            self._setup_pipeline()

            logger.info(
                "Pipeline initialized successfully",
                extra={
                    "noise_reduction_enabled": self._enable_noise_reduction,
                    "stages": self._get_stage_names(),
                },
            )

        except Exception as e:
            logger.error(f"Pipeline initialization failed: {e}")
            raise PipelineError(f"Initialization failed: {e}")

    def _get_stage_names(self) -> list[str]:
        """Get list of active stage names."""
        stages = []
        if self._enable_noise_reduction and self.noise_reduction_stage:
            stages.append("noise_reduction")
        stages.append("vad")
        if settings.enable_music_filter and self.music_filter_stage:
            stages.append("music_filter")
        stages.extend(["asr", "rvfm", "aggregator", "classifier"])
        return stages

    def _setup_pipeline(self) -> None:
        """
        Configure pipeline stage connections.

        Pipeline flow:
        [Input] → [NoiseReduction]? → [VAD] → [ASR + RVFM parallel] → [Aggregator] → [Classifier] → [Output]
        """
        # If noise reduction is enabled, it feeds into VAD
        if self._enable_noise_reduction and self.noise_reduction_stage:
            self.noise_reduction_stage.connect(self.vad_stage)
            logger.debug("Pipeline: NoiseReduction → VAD")

        # VAD outputs to both ASR and RVFM (parallel execution).
        # If music filter is enabled, insert it between VAD and ASR/RVFM.
        if settings.enable_music_filter and self.music_filter_stage:
            self.vad_stage.connect(self.music_filter_stage)
            self.music_filter_stage.connect(self.asr_stage)
            self.music_filter_stage.connect(self.rvfm_stage)
            logger.debug("Pipeline: VAD -> MusicFilter -> [ASR, RVFM] (parallel)")
        else:
            self.vad_stage.connect(self.asr_stage)
            self.vad_stage.connect(self.rvfm_stage)
            logger.debug("Pipeline: VAD -> [ASR, RVFM] (parallel)")

        # ASR and RVFM output to aggregator
        self.asr_stage.connect(self.aggregator_stage)
        self.rvfm_stage.connect(self.aggregator_stage)
        logger.debug("Pipeline: [ASR, RVFM] → Aggregator")

        # Aggregator outputs to classifier
        self.aggregator_stage.connect(self.classifier_stage)
        logger.debug("Pipeline: Aggregator → Classifier")

        # Classifier outputs to pipeline output queue (consumed by _output_processor)
        self.classifier_stage.output_queues.append(self._output_queue)

    async def start(self) -> None:
        """Start the pipeline processing."""
        if self._running:
            return

        self._running = True
        self._metrics.started_at = datetime.now()

        # Build list of stage tasks
        stage_tasks = []

        # Add noise reduction if enabled
        if self._enable_noise_reduction and self.noise_reduction_stage:
            stage_tasks.append(asyncio.create_task(self.noise_reduction_stage.start()))

        # Add core stages
        stage_tasks.append(asyncio.create_task(self.vad_stage.start()))

        if settings.enable_music_filter and self.music_filter_stage:
            stage_tasks.append(asyncio.create_task(self.music_filter_stage.start()))

        stage_tasks.extend([
            asyncio.create_task(self.asr_stage.start()),
            asyncio.create_task(self.rvfm_stage.start()),
            asyncio.create_task(self.aggregator_stage.start()),
            asyncio.create_task(self.classifier_stage.start()),
        ])

        # Add processor tasks
        stage_tasks.extend([
            asyncio.create_task(self._input_processor()),
            asyncio.create_task(self._output_processor()),
        ])

        self._tasks = stage_tasks

        logger.info(
            "Pipeline started",
            extra={
                "num_stages": len(self._tasks) - 2,  # Exclude processor tasks
                "noise_reduction": self._enable_noise_reduction,
            },
        )

    async def stop(self) -> None:
        """Stop the pipeline processing."""
        if not self._running:
            return

        self._running = False

        # Build list of stages to stop
        stop_tasks = []

        if self._enable_noise_reduction and self.noise_reduction_stage:
            stop_tasks.append(self.noise_reduction_stage.stop())

        stop_tasks.append(self.vad_stage.stop())

        if settings.enable_music_filter and self.music_filter_stage:
            stop_tasks.append(self.music_filter_stage.stop())

        stop_tasks.extend([
            self.asr_stage.stop(),
            self.rvfm_stage.stop(),
            self.aggregator_stage.stop(),
            self.classifier_stage.stop(),
        ])

        # Stop all stages
        await asyncio.gather(*stop_tasks)

        # Cancel tasks
        for task in self._tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        self._tasks.clear()

        logger.info("Pipeline stopped")

    async def process_audio(
        self,
        audio_data: bytes,
        sample_rate: int = 16000,
        ride_id: Optional[str] = None,
    ) -> None:
        """
        Submit audio chunk for processing.

        Args:
            audio_data: Raw audio bytes (16-bit PCM)
            sample_rate: Audio sample rate
            ride_id: Optional ride ID for tracking
        """
        if not self._running:
            raise PipelineError("Pipeline not running")

        chunk = AudioChunkData(
            data=audio_data,
            sample_rate=sample_rate,
            ride_id=ride_id,
        )

        event = PipelineEvent(
            event_type=EventType.AUDIO_CHUNK,
            data=chunk,
            ride_id=ride_id,
        )

        await self._input_queue.put(event)
        self._metrics.total_chunks_processed += 1
        self._metrics.last_event_at = datetime.now()

    async def _input_processor(self) -> None:
        """Process input queue and route to first pipeline stage."""
        # Determine first stage (noise reduction if enabled, otherwise VAD)
        if self._enable_noise_reduction and self.noise_reduction_stage:
            first_stage = self.noise_reduction_stage
        else:
            first_stage = self.vad_stage

        while self._running:
            try:
                event = await asyncio.wait_for(
                    self._input_queue.get(),
                    timeout=0.1,
                )
                await first_stage.input_queue.put(event)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Input processor error: {e}")
                if self.on_error:
                    self.on_error(e)

    async def _output_processor(self) -> None:
        """Process output from classifier stage and invoke callbacks."""
        while self._running:
            try:
                # Get output from classifier via the pipeline output queue
                event = await asyncio.wait_for(
                    self._output_queue.get(),
                    timeout=0.1,
                )

                # Route based on event type
                if event.event_type == EventType.TRANSCRIPT:
                    self._metrics.total_transcripts += 1
                    if self.on_transcript:
                        segment = event.data
                        if isinstance(segment, TranscriptSegment):
                            # Attach ride_id from event to segment for callback routing
                            segment.ride_id = event.ride_id
                            self.on_transcript(segment)

                elif event.event_type == EventType.THREAT_DETECTED:
                    self._metrics.total_threats_detected += 1
                    if self.on_threat:
                        assessment = event.data
                        if isinstance(assessment, ThreatAssessment):
                            # Attach ride_id from event to assessment for callback routing
                            assessment.ride_id = event.ride_id
                            self.on_threat(assessment)

                elif event.event_type == EventType.PIPELINE_ERROR:
                    if self.on_error:
                        self.on_error(Exception(event.data.get("error", "Unknown error")))

            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Output processor error: {e}")
                if self.on_error:
                    self.on_error(e)

    def register_speaker(
        self,
        speaker_id: str,
        embedding: list[float],
        role: str = "unknown",
    ) -> None:
        """
        Register a speaker profile for RVFM matching.

        Args:
            speaker_id: Unique speaker identifier
            embedding: 192-dim voice embedding
            role: Speaker role (passenger, driver, unknown)
        """
        import numpy as np
        embedding_np = np.array(embedding, dtype=np.float32)

        # Convert string role to SpeakerRole enum
        try:
            speaker_role = SpeakerRole(role.lower())
        except ValueError:
            logger.warning(f"Invalid speaker role '{role}', defaulting to UNKNOWN")
            speaker_role = SpeakerRole.UNKNOWN

        self.rvfm_stage.register_speaker(speaker_id, embedding_np, role=speaker_role)
        logger.info(f"Registered speaker for pipeline: {speaker_id} ({speaker_role.value})")

    def clear_speakers(self) -> None:
        """Clear all registered speaker profiles."""
        self.rvfm_stage.clear_speakers()

    def get_status(self) -> dict:
        """Get pipeline status and metrics."""
        # Build stages status
        stages_status = {}

        if self._enable_noise_reduction and self.noise_reduction_stage:
            stages_status["noise_reduction"] = {
                "loaded": self.noise_reduction_stage.model.is_loaded if self.noise_reduction_stage.model else False,
                "backend": self.noise_reduction_stage.model.name if self.noise_reduction_stage.model else None,
            }

        stages_status.update({
            "vad": {"loaded": self.vad_stage.model.is_loaded},
            "asr": {"loaded": self.asr_stage.model.is_loaded},
            "rvfm": {"loaded": self.rvfm_stage.model.is_loaded},
            "classifier": {"loaded": self.classifier_stage.model.is_loaded},
        })

        return {
            "running": self._running,
            "noise_reduction_enabled": self._enable_noise_reduction,
            "metrics": {
                "chunks_processed": self._metrics.total_chunks_processed,
                "speech_segments": self._metrics.total_speech_segments,
                "transcripts": self._metrics.total_transcripts,
                "threats_detected": self._metrics.total_threats_detected,
                "avg_latency_ms": self._metrics.avg_latency_ms,
                "max_latency_ms": self._metrics.max_latency_ms,
            },
            "stages": stages_status,
            "started_at": self._metrics.started_at.isoformat() if self._metrics.started_at else None,
            "last_event_at": self._metrics.last_event_at.isoformat() if self._metrics.last_event_at else None,
        }


# Factory function for creating configured pipeline
async def create_pipeline(
    on_transcript: Optional[Callable] = None,
    on_threat: Optional[Callable] = None,
    on_error: Optional[Callable] = None,
    enable_noise_reduction: bool = True,
    noise_reduction_backend: str = "auto",
) -> PipelineOrchestrator:
    """
    Create and initialize a pipeline orchestrator.

    Args:
        on_transcript: Callback for transcript events
        on_threat: Callback for threat events
        on_error: Callback for error events
        enable_noise_reduction: Whether to enable noise reduction stage
        noise_reduction_backend: Backend for noise reduction
                                ("auto", "rnnoise", "spectral", "adaptive")

    Returns:
        Initialized PipelineOrchestrator

    Example:
        ```python
        pipeline = await create_pipeline(
            on_transcript=lambda t: print(f"Transcript: {t.text}"),
            on_threat=lambda a: print(f"THREAT: {a.level}"),
            enable_noise_reduction=True,
            noise_reduction_backend="spectral",
        )

        await pipeline.start()

        # Process audio chunks
        await pipeline.process_audio(audio_bytes, sample_rate=16000, ride_id="ride-123")

        await pipeline.stop()
        ```
    """
    pipeline = PipelineOrchestrator(
        on_transcript=on_transcript,
        on_threat=on_threat,
        on_error=on_error,
        enable_noise_reduction=enable_noise_reduction,
        noise_reduction_backend=noise_reduction_backend,
    )

    await pipeline.initialize()

    return pipeline
