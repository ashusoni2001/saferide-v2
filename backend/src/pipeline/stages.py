"""
Pipeline Stages

Individual processing stages for the audio pipeline.
Each stage wraps an ML model and processes events asynchronously.
"""

import asyncio
from typing import Optional
import numpy as np

from src.core import get_logger, settings
from src.core.types import (
    EventType,
    PipelineEvent,
    AudioChunkData,
    AudioFormat,
    TranscriptSegment,
    ThreatAssessment,
    ThreatLevel,
    SpeakerRole,
)
from src.core.exceptions import PipelineStageError
from src.models import (
    SileroVAD,
    WhisperASR,
    ECAPASpeakerEncoder,
    HingBERTClassifier,
    NoiseReductionModel,
    create_noise_reduction,
)
from .base import PipelineStage

logger = get_logger(__name__)


class NoiseReductionStage(PipelineStage):
    """
    Noise Reduction Stage.

    First stage in the pipeline that cleans audio before VAD.
    Critical for in-vehicle environments with engine, road, and wind noise.

    Input: AUDIO_CHUNK with raw audio
    Output: AUDIO_CHUNK with cleaned audio
    """

    def __init__(
        self,
        model: Optional[NoiseReductionModel] = None,
        backend: str = "auto",
    ):
        """
        Initialize noise reduction stage.

        Args:
            model: Pre-configured noise reduction model
            backend: Backend to use if model not provided
                    ("auto", "rnnoise", "spectral", "adaptive")
        """
        super().__init__("noise_reduction")
        self.model = model
        self._backend = backend

    async def initialize(self) -> None:
        """Initialize the noise reduction model."""
        if self.model is None:
            self.model = create_noise_reduction(
                backend=self._backend,
                device="cpu",  # Noise reduction typically runs on CPU
            )

        await self.model.load()
        logger.info(
            f"Noise reduction stage initialized",
            extra={"backend": self.model.name},
        )

    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Process audio chunk through noise reduction.

        Args:
            event: Pipeline event with audio data

        Returns:
            AUDIO_CHUNK event with cleaned audio
        """
        if event.event_type != EventType.AUDIO_CHUNK:
            return event  # Pass through non-audio events

        try:
            audio_data: AudioChunkData = event.data

            # Convert bytes to float32 numpy array (format-aware)
            if audio_data.format == AudioFormat.FLOAT32:
                audio_np = np.frombuffer(audio_data.data, dtype=np.float32)
            else:
                audio_np = np.frombuffer(audio_data.data, dtype=np.int16).astype(np.float32)
                audio_np = audio_np / 32768.0  # Normalize to [-1, 1]

            # Apply noise reduction
            result = await self.model.reduce_noise(
                audio_np,
                sample_rate=audio_data.sample_rate,
            )

            # Keep as float32 to avoid quantization loss (int16 round-trip).
            # Downstream stages (VAD) detect the format and skip re-normalization.
            cleaned_bytes = result.audio.astype(np.float32).tobytes()

            # Create new AudioChunkData with cleaned audio
            cleaned_audio_data = AudioChunkData(
                data=cleaned_bytes,
                sample_rate=audio_data.sample_rate,
                channels=audio_data.channels,
                format=AudioFormat.FLOAT32,
                timestamp=audio_data.timestamp,
                duration_ms=audio_data.duration_ms,
                ride_id=audio_data.ride_id,
            )

            # Return cleaned audio event
            return PipelineEvent(
                event_type=EventType.AUDIO_CHUNK,
                data=cleaned_audio_data,
                ride_id=event.ride_id,
                metadata={
                    **event.metadata,
                    "noise_reduced": True,
                    "snr_improvement_db": result.snr_improvement_db,
                    "nr_inference_ms": result.inference_time_ms,
                },
            )

        except Exception as e:
            logger.error(f"Noise reduction processing error: {e}")
            # On error, pass through original audio rather than failing
            logger.warning("Passing through original audio due to NR error")
            return event


class VADStage(PipelineStage):
    """
    Voice Activity Detection Stage.

    Detects speech segments in audio stream and emits
    SPEECH_START and SPEECH_END events.
    """

    def __init__(self, model: Optional[SileroVAD] = None):
        super().__init__("vad")
        self.model = model or SileroVAD(
            device=settings.whisper_device,
            threshold=settings.vad_threshold,
            min_speech_ms=settings.vad_min_speech_ms,
            min_silence_ms=settings.vad_min_silence_ms,
        )
        self._is_speaking = False
        self._speech_start_time = 0.0
        self._speech_buffer: list[np.ndarray] = []
        self._silence_chunks = 0
        # Number of consecutive silence chunks before ending speech.
        # Each chunk is ~100ms (audio_chunk_ms=100 in config).
        # 18 chunks = ~1.8s of silence required before ending a segment.
        # This merges nearby speech into longer 3-5s segments that Whisper
        # handles much more accurately, especially for Hindi.
        self._silence_hangover = 18

    async def initialize(self) -> None:
        """Initialize the VAD model."""
        await self.model.load()
        logger.info("VAD stage initialized")

    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Process audio chunk for voice activity.

        Args:
            event: Pipeline event with audio data

        Returns:
            SPEECH_START, SPEECH_END, or None
        """
        if event.event_type != EventType.AUDIO_CHUNK:
            return event  # Pass through non-audio events

        try:
            audio_data: AudioChunkData = event.data

            # Convert bytes to float32 numpy array (format-aware).
            # After NR stage: format is FLOAT32 (already normalized).
            # Without NR: format is INT16 (needs normalization).
            if audio_data.format == AudioFormat.FLOAT32:
                audio_np = np.frombuffer(audio_data.data, dtype=np.float32)
            else:
                audio_np = np.frombuffer(audio_data.data, dtype=np.int16).astype(np.float32)
                audio_np = audio_np / 32768.0  # Normalize to [-1, 1]

            # Detect speech
            is_speech, confidence = await self.model.is_speech(
                audio_np,
                sample_rate=audio_data.sample_rate,
            )

            # Music rejection heuristic (Session 17)
            # Borderline VAD confidence often comes from background music.
            # Speech has high crest factor (dynamic) and moderate ZCR.
            # Music is compressed (low crest) with low ZCR.
            if is_speech and 0.4 <= confidence < 0.7:
                rms = float(np.sqrt(np.mean(audio_np ** 2)))
                if rms > 0.005:  # Only check if there's actual energy
                    peak = float(np.max(np.abs(audio_np)))
                    crest_factor = peak / (rms + 1e-10)
                    zero_crossings = float(
                        np.sum(np.diff(np.sign(audio_np)) != 0) / max(len(audio_np), 1)
                    )
                    if crest_factor < 3.0 and zero_crossings < 0.1:
                        logger.debug(
                            f"VAD: music rejection (conf={confidence:.3f}, "
                            f"crest={crest_factor:.1f}, zcr={zero_crossings:.3f})"
                        )
                        is_speech = False

            # Debug logging for VAD decisions (log every 10th chunk)
            if hasattr(self, '_chunk_count'):
                self._chunk_count += 1
            else:
                self._chunk_count = 0

            if self._chunk_count % 10 == 0:
                logger.debug(
                    f"VAD: chunk={self._chunk_count}, is_speech={is_speech}, "
                    f"confidence={confidence:.3f}, speaking={self._is_speaking}"
                )

            # State machine for speech detection with silence hangover
            if is_speech and not self._is_speaking:
                # Speech started
                self._is_speaking = True
                self._silence_chunks = 0
                self._speech_start_time = audio_data.timestamp
                self._speech_buffer = [audio_np]

                return PipelineEvent(
                    event_type=EventType.SPEECH_START,
                    data={
                        "timestamp": audio_data.timestamp,
                        "confidence": confidence,
                    },
                    ride_id=event.ride_id,
                    metadata=event.metadata,
                )

            elif is_speech and self._is_speaking:
                # Speech continuing - buffer audio and reset silence counter
                self._speech_buffer.append(audio_np)
                self._silence_chunks = 0
                return None

            elif not is_speech and self._is_speaking:
                # Silence during speech - apply hangover
                self._silence_chunks += 1
                self._speech_buffer.append(audio_np)  # Keep buffering during hangover

                if self._silence_chunks >= self._silence_hangover:
                    # Enough silence - speech truly ended
                    self._is_speaking = False
                    self._silence_chunks = 0

                    # Concatenate buffered audio
                    full_audio = np.concatenate(self._speech_buffer)
                    self._speech_buffer = []

                    # Use sample count for duration — wall-clock timestamps
                    # are unreliable because Whisper's synchronous inference
                    # blocks the event loop, compressing subsequent timestamps.
                    duration = len(full_audio) / audio_data.sample_rate
                    logger.debug(
                        f"VAD: speech segment complete, duration={duration:.2f}s, "
                        f"samples={len(full_audio)}"
                    )

                    return PipelineEvent(
                        event_type=EventType.SPEECH_END,
                        data={
                            "audio": full_audio,
                            "start_time": self._speech_start_time,
                            "end_time": self._speech_start_time + duration,
                            "duration": duration,
                            "sample_rate": audio_data.sample_rate,
                        },
                        ride_id=event.ride_id,
                        metadata=event.metadata,
                    )

                return None  # Still in hangover, waiting for more silence

            return None  # No state change

        except Exception as e:
            logger.error(f"VAD processing error: {e}")
            raise PipelineStageError("vad", str(e))


class ASRStage(PipelineStage):
    """
    Automatic Speech Recognition Stage.

    Transcribes speech audio to text using Whisper.
    """

    def __init__(self, model: Optional[WhisperASR] = None):
        super().__init__("asr")
        self.model = model or WhisperASR(
            model_size=settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
            language=settings.whisper_language,
        )

    async def initialize(self) -> None:
        """Initialize the ASR model."""
        await self.model.load()
        logger.info("ASR stage initialized")

    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Transcribe speech audio.

        Args:
            event: SPEECH_END event with audio data

        Returns:
            TRANSCRIPT event with text
        """
        if event.event_type != EventType.SPEECH_END:
            return event  # Pass through other events

        try:
            audio = event.data["audio"]
            sample_rate = event.data.get("sample_rate", 16000)
            start_time = event.data["start_time"]
            end_time = event.data["end_time"]
            # Always use sample-based duration — it's reliable even when
            # the event loop was blocked by previous Whisper inference.
            duration = len(audio) / sample_rate

            # Skip very short segments — Whisper hallucinates on short audio
            # and Hindi recognition is unreliable under 1 second.
            if duration < 1.0:
                logger.debug(f"ASR: skipping short segment ({duration:.2f}s)")
                return None

            # Transcribe
            result = await self.model.transcribe(
                audio,
                sample_rate=sample_rate,
            )

            if not result.text.strip():
                return None  # No transcription

            logger.info(f"ASR: \"{result.text}\" ({duration:.1f}s, {result.language})")

            # Create transcript segment
            segment = TranscriptSegment(
                text=result.text,
                start_time=start_time,
                end_time=end_time,
                language=result.language,
                confidence=result.language_probability,
            )

            return PipelineEvent(
                event_type=EventType.TRANSCRIPT,
                data=segment,
                ride_id=event.ride_id,
                metadata={
                    **event.metadata,
                    "asr_inference_ms": result.inference_time_ms,
                    "audio_duration": result.duration,
                },
            )

        except Exception as e:
            logger.error(f"ASR processing error: {e}")
            raise PipelineStageError("asr", str(e))


class RVFMStage(PipelineStage):
    """
    Real-time Voice Fingerprint Matching Stage.

    Identifies speakers using ECAPA-TDNN embeddings.
    Runs in parallel with ASR for optimal latency.
    """

    def __init__(self, model: Optional[ECAPASpeakerEncoder] = None):
        super().__init__("rvfm")
        self.model = model or ECAPASpeakerEncoder(
            device=settings.whisper_device,
        )
        self._speaker_profiles: dict[str, np.ndarray] = {}

    async def initialize(self) -> None:
        """Initialize the speaker encoder."""
        await self.model.load()
        logger.info("RVFM stage initialized")

    def register_speaker(
        self,
        speaker_id: str,
        embedding: np.ndarray,
    ) -> None:
        """Register a speaker profile for matching."""
        self._speaker_profiles[speaker_id] = embedding
        logger.info(f"Registered speaker: {speaker_id}")

    def clear_speakers(self) -> None:
        """Clear all registered speakers."""
        self._speaker_profiles.clear()

    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Identify speaker from speech audio.

        Args:
            event: SPEECH_END event with audio data

        Returns:
            SPEAKER_IDENTIFIED event
        """
        if event.event_type != EventType.SPEECH_END:
            return event

        try:
            audio = event.data["audio"]

            # Skip if no speakers registered
            if not self._speaker_profiles:
                return PipelineEvent(
                    event_type=EventType.SPEAKER_IDENTIFIED,
                    data={
                        "speaker_id": None,
                        "speaker_role": SpeakerRole.UNKNOWN,
                        "similarity": 0.0,
                    },
                    ride_id=event.ride_id,
                    metadata=event.metadata,
                )

            # Match speaker
            speaker_id, similarity = await self.model.match_speaker(
                audio,
                self._speaker_profiles,
                threshold=settings.speaker_similarity_threshold,
            )

            # Determine role from metadata (set during enrollment)
            speaker_role = SpeakerRole.UNKNOWN
            if speaker_id and "speaker_roles" in event.metadata:
                speaker_role = event.metadata["speaker_roles"].get(
                    speaker_id, SpeakerRole.UNKNOWN
                )

            return PipelineEvent(
                event_type=EventType.SPEAKER_IDENTIFIED,
                data={
                    "speaker_id": speaker_id,
                    "speaker_role": speaker_role,
                    "similarity": similarity,
                    "start_time": event.data["start_time"],
                    "end_time": event.data["end_time"],
                },
                ride_id=event.ride_id,
                metadata=event.metadata,
            )

        except Exception as e:
            logger.error(f"RVFM processing error: {e}")
            raise PipelineStageError("rvfm", str(e))


class ClassificationStage(PipelineStage):
    """
    Threat Classification Stage.

    Analyzes transcript text for potential threats.
    """

    def __init__(self, model: Optional[HingBERTClassifier] = None):
        super().__init__("classifier")
        self.model = model or HingBERTClassifier(
            device=settings.classifier_device,
        )

    async def initialize(self) -> None:
        """Initialize the classifier model."""
        await self.model.load()
        logger.info("Classification stage initialized")

    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Classify transcript for threats.

        Args:
            event: TRANSCRIPT event with text

        Returns:
            THREAT_DETECTED event if threat found
        """
        if event.event_type != EventType.TRANSCRIPT:
            return event

        try:
            segment: TranscriptSegment = event.data

            # Classify text
            result = await self.model.classify(
                segment.text,
                language=segment.language,
            )

            # Create threat assessment
            assessment = ThreatAssessment(
                level=result.level,
                score=result.score,
                confidence=result.confidence,
                categories=result.categories,
                transcript=segment.text,
                speaker_id=segment.speaker_id,
            )

            # Only emit if threat detected
            if result.level != ThreatLevel.SAFE:
                return PipelineEvent(
                    event_type=EventType.THREAT_DETECTED,
                    data=assessment,
                    ride_id=event.ride_id,
                    metadata={
                        **event.metadata,
                        "classification_ms": result.inference_time_ms,
                    },
                )

            # Return transcript event with assessment attached
            return PipelineEvent(
                event_type=EventType.TRANSCRIPT,
                data=segment,
                ride_id=event.ride_id,
                metadata={
                    **event.metadata,
                    "threat_assessment": assessment,
                },
            )

        except Exception as e:
            logger.error(f"Classification error: {e}")
            raise PipelineStageError("classifier", str(e))


class AggregatorStage(PipelineStage):
    """
    Result Aggregation Stage.

    Combines results from parallel RVFM and ASR paths,
    then routes to classification.
    """

    def __init__(self):
        super().__init__("aggregator")
        self._pending_transcripts: dict[str, TranscriptSegment] = {}
        self._pending_speakers: dict[str, dict] = {}

    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Aggregate parallel processing results.

        Waits for both TRANSCRIPT and SPEAKER_IDENTIFIED events
        for the same time window, then combines them.
        """
        # Create key from time window
        if event.event_type == EventType.TRANSCRIPT:
            segment: TranscriptSegment = event.data
            key = f"{event.ride_id}:{segment.start_time:.2f}"

            # Check if speaker already identified
            if key in self._pending_speakers:
                speaker_data = self._pending_speakers.pop(key)
                segment.speaker_id = speaker_data.get("speaker_id")
                segment.speaker_role = speaker_data.get("speaker_role", SpeakerRole.UNKNOWN)

                return PipelineEvent(
                    event_type=EventType.TRANSCRIPT,
                    data=segment,
                    ride_id=event.ride_id,
                    metadata=event.metadata,
                )
            else:
                self._pending_transcripts[key] = segment
                # Set timeout to emit without speaker if RVFM is slow
                asyncio.create_task(self._timeout_emit(key, event))
                return None

        elif event.event_type == EventType.SPEAKER_IDENTIFIED:
            speaker_data = event.data
            key = f"{event.ride_id}:{speaker_data['start_time']:.2f}"

            # Check if transcript already exists
            if key in self._pending_transcripts:
                segment = self._pending_transcripts.pop(key)
                segment.speaker_id = speaker_data.get("speaker_id")
                segment.speaker_role = speaker_data.get("speaker_role", SpeakerRole.UNKNOWN)

                return PipelineEvent(
                    event_type=EventType.TRANSCRIPT,
                    data=segment,
                    ride_id=event.ride_id,
                    metadata=event.metadata,
                )
            else:
                self._pending_speakers[key] = speaker_data
                return None

        return event

    async def _timeout_emit(
        self,
        key: str,
        original_event: PipelineEvent,
        timeout: float = 0.5,
    ) -> None:
        """Emit transcript after timeout if speaker not identified."""
        await asyncio.sleep(timeout)

        if key in self._pending_transcripts:
            segment = self._pending_transcripts.pop(key)
            # Emit without speaker identification
            await self.emit(PipelineEvent(
                event_type=EventType.TRANSCRIPT,
                data=segment,
                ride_id=original_event.ride_id,
                metadata=original_event.metadata,
            ))
