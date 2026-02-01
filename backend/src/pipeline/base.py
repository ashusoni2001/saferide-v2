"""
Pipeline Base Classes

Foundation for the async event-driven audio processing pipeline.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
import asyncio
import time


class EventType(Enum):
    """Pipeline event types."""

    AUDIO_CHUNK = "audio_chunk"
    SPEECH_START = "speech_start"
    SPEECH_END = "speech_end"
    TRANSCRIPT = "transcript"
    SPEAKER_IDENTIFIED = "speaker_identified"
    THREAT_DETECTED = "threat_detected"
    PIPELINE_ERROR = "pipeline_error"


@dataclass
class AudioChunk:
    """Represents a chunk of audio data."""

    data: bytes
    sample_rate: int = 16000
    channels: int = 1
    timestamp: float = field(default_factory=time.time)
    duration_ms: float = 0.0

    def __post_init__(self):
        if self.duration_ms == 0.0:
            # Calculate duration from data size
            bytes_per_sample = 2  # 16-bit audio
            num_samples = len(self.data) // (bytes_per_sample * self.channels)
            self.duration_ms = (num_samples / self.sample_rate) * 1000


@dataclass
class PipelineEvent:
    """Event passed between pipeline stages."""

    event_type: EventType
    data: Any
    timestamp: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)
    source_stage: Optional[str] = None


class PipelineStage(ABC):
    """
    Base class for pipeline stages.

    Each stage processes events asynchronously and emits results
    to the next stage via an output queue.
    """

    def __init__(self, name: str):
        self.name = name
        self.input_queue: asyncio.Queue[PipelineEvent] = asyncio.Queue()
        self.output_queues: list[asyncio.Queue[PipelineEvent]] = []
        self._running = False
        self._task: Optional[asyncio.Task] = None

    def connect(self, next_stage: "PipelineStage") -> None:
        """Connect this stage's output to another stage's input."""
        self.output_queues.append(next_stage.input_queue)

    async def emit(self, event: PipelineEvent) -> None:
        """Emit an event to all connected stages."""
        event.source_stage = self.name
        for queue in self.output_queues:
            await queue.put(event)

    @abstractmethod
    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Process an incoming event.

        Override this method to implement stage-specific logic.
        Return None to suppress output, or return an event to emit.
        """
        pass

    async def _run(self) -> None:
        """Main processing loop."""
        while self._running:
            try:
                event = await asyncio.wait_for(
                    self.input_queue.get(), timeout=0.1
                )
                result = await self.process(event)
                if result is not None:
                    await self.emit(result)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                error_event = PipelineEvent(
                    event_type=EventType.PIPELINE_ERROR,
                    data={"error": str(e), "stage": self.name},
                )
                await self.emit(error_event)

    async def start(self) -> None:
        """Start the pipeline stage."""
        self._running = True
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        """Stop the pipeline stage."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
