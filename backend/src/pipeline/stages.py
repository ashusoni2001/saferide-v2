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


class MusicFilterStage(PipelineStage):
    """
    Music vs Speech Discrimination Stage.

    Analyzes SPEECH_END segments using spectral features to reject music
    before it reaches ASR (which would produce garbage transcripts that
    trigger false threat classifications).

    Uses 4 features from librosa:
    1. Spectral flatness (Wiener entropy) — music is tonal (low), speech is noisy (high)
    2. MFCC delta variance — speech has high temporal variation, music is stable
    3. Spectral centroid CV — speech frequency varies rapidly, music is steady
    4. RMS autocorrelation peak — music has rhythmic periodicity, speech is aperiodic

    Safety principle: every edge case defaults to passing through.
    Only high-confidence music (score > threshold across 4 weighted features) is rejected.
    """

    # Feature weights (sum to 1.0)
    WEIGHT_SPECTRAL_FLATNESS = 0.35
    WEIGHT_MFCC_DELTA_VAR = 0.25
    WEIGHT_CENTROID_VAR = 0.20
    WEIGHT_AUTOCORR_PEAK = 0.20

    # Minimum segment duration for reliable spectral analysis
    MIN_ANALYSIS_DURATION = 1.0

    def __init__(self):
        super().__init__("music_filter")

    async def initialize(self) -> None:
        """No model to load — uses librosa feature extraction."""
        logger.info(
            f"Music filter stage initialized "
            f"(threshold={settings.music_confidence_threshold}, "
            f"enabled={settings.enable_music_filter})"
        )

    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Filter music segments from SPEECH_END events.

        Returns the event unchanged if speech, or None if music (suppressed).
        """
        # Pass through everything except SPEECH_END
        if event.event_type != EventType.SPEECH_END:
            return event

        # Bypass if disabled
        if not settings.enable_music_filter:
            return event

        try:
            audio = event.data["audio"]
            sample_rate = event.data.get("sample_rate", 16000)
            duration = event.data.get("duration", len(audio) / sample_rate)

            # Skip very short segments — not enough data for reliable features
            if duration < self.MIN_ANALYSIS_DURATION:
                logger.debug(
                    f"Music filter: skipping short segment ({duration:.2f}s)"
                )
                return event

            # Skip near-silent audio
            rms_level = float(np.sqrt(np.mean(audio ** 2)))
            if rms_level < 0.01:
                logger.debug(
                    f"Music filter: skipping near-silent segment (rms={rms_level:.4f})"
                )
                return event

            # CPU-bound librosa extraction in thread pool
            music_score, features = await asyncio.to_thread(
                self._compute_music_score, audio, sample_rate
            )

            is_music = music_score > settings.music_confidence_threshold

            if is_music:
                logger.info(
                    f"Music filter: REJECTED segment ({duration:.1f}s, "
                    f"score={music_score:.3f}, "
                    f"threshold={settings.music_confidence_threshold})",
                    extra={"features": features, "ride_id": event.ride_id},
                )
                return None  # Suppress — do not pass to ASR/RVFM

            logger.debug(
                f"Music filter: passed ({duration:.1f}s, score={music_score:.3f})"
            )

            # Attach music score to metadata for observability
            return PipelineEvent(
                event_type=event.event_type,
                data=event.data,
                ride_id=event.ride_id,
                metadata={
                    **event.metadata,
                    "music_score": music_score,
                    "music_features": features,
                },
            )

        except Exception as e:
            # SAFETY: On ANY error, pass segment through.
            # False negative (missing music) is acceptable.
            # False positive (blocking speech) is NOT acceptable.
            logger.warning(
                f"Music filter error — passing segment through: {e}",
                extra={"ride_id": event.ride_id},
            )
            return event

    @staticmethod
    def _compute_music_score(
        audio: np.ndarray,
        sample_rate: int,
    ) -> tuple[float, dict]:
        """
        Compute music probability score from spectral features.

        Runs in a thread pool (CPU-bound, ~10-20ms for 3-5s audio).

        Returns:
            (music_score, feature_dict) where music_score is [0, 1].
        """
        import librosa

        n_fft = 2048
        hop_length = 512

        # --- Feature 1: Spectral Flatness ---
        # Wiener entropy: 0 = pure tone (music), 1 = white noise
        # Speech ~0.1-0.5 (noisy), music ~0.001-0.05 (tonal)
        flatness = librosa.feature.spectral_flatness(
            y=audio, n_fft=n_fft, hop_length=hop_length
        )
        mean_flatness = float(np.mean(flatness))
        # Invert: low flatness = high music score
        # Map: flatness 0.0 → 1.0 (music), flatness 0.3+ → 0.0 (speech)
        flatness_score = float(np.clip(1.0 - (mean_flatness / 0.3), 0.0, 1.0))

        # --- Feature 2: MFCC Delta Variance ---
        # Speech has rapid phoneme changes (high delta variance).
        # Music has sustained notes/chords (low delta variance).
        mfccs = librosa.feature.mfcc(
            y=audio, sr=sample_rate, n_mfcc=13,
            n_fft=n_fft, hop_length=hop_length,
        )
        mfcc_delta = librosa.feature.delta(mfccs)
        # Mean variance across MFCC coefficients (skip c0 = energy)
        delta_var = float(np.mean(np.var(mfcc_delta[1:], axis=1)))
        # Map: low variance → music, high variance → speech
        # Speech delta_var typically 0.5-5.0+, music 0.01-0.3
        # Use 4.0 as normalization range to cover the full speech range
        mfcc_score = float(np.clip(1.0 - (delta_var / 4.0), 0.0, 1.0))

        # --- Feature 3: Spectral Centroid Coefficient of Variation ---
        # Speech: centroid varies rapidly (vowels low, consonants high)
        # Music: centroid is relatively stable
        centroid = librosa.feature.spectral_centroid(
            y=audio, sr=sample_rate, n_fft=n_fft, hop_length=hop_length
        )
        centroid_mean = float(np.mean(centroid))
        centroid_std = float(np.std(centroid))
        centroid_cv = centroid_std / (centroid_mean + 1e-10)
        # Map: low CV → music (stable), high CV → speech (varying)
        # Speech CV typically 0.3-0.8, music 0.05-0.25
        centroid_score = float(np.clip(1.0 - (centroid_cv / 0.5), 0.0, 1.0))

        # --- Feature 4: RMS Autocorrelation Peak (Rhythmic Periodicity) ---
        # Music has rhythmic patterns → strong autocorrelation peaks
        # Speech is aperiodic at the utterance level
        rms = librosa.feature.rms(
            y=audio, frame_length=n_fft, hop_length=hop_length
        )[0]
        if len(rms) > 4:
            rms_normalized = rms - np.mean(rms)
            autocorr = np.correlate(rms_normalized, rms_normalized, mode="full")
            autocorr = autocorr[len(autocorr) // 2:]  # Positive lags only
            if autocorr[0] > 0:
                autocorr = autocorr / autocorr[0]
            # Peak in lags 3+ (skip near-zero lags, always high)
            autocorr_peak = float(np.max(autocorr[3:])) if len(autocorr) > 3 else 0.0
        else:
            autocorr_peak = 0.0
        # Map: high autocorrelation → music
        # Music peaks typically 0.3-0.9, speech 0.0-0.2
        autocorr_score = float(np.clip(autocorr_peak / 0.5, 0.0, 1.0))

        # --- Weighted Score ---
        music_score = (
            MusicFilterStage.WEIGHT_SPECTRAL_FLATNESS * flatness_score
            + MusicFilterStage.WEIGHT_MFCC_DELTA_VAR * mfcc_score
            + MusicFilterStage.WEIGHT_CENTROID_VAR * centroid_score
            + MusicFilterStage.WEIGHT_AUTOCORR_PEAK * autocorr_score
        )
        music_score = float(np.clip(music_score, 0.0, 1.0))

        features = {
            "spectral_flatness": round(mean_flatness, 4),
            "flatness_score": round(flatness_score, 3),
            "mfcc_delta_var": round(delta_var, 4),
            "mfcc_score": round(mfcc_score, 3),
            "centroid_cv": round(centroid_cv, 4),
            "centroid_score": round(centroid_score, 3),
            "autocorr_peak": round(autocorr_peak, 4),
            "autocorr_score": round(autocorr_score, 3),
        }

        return music_score, features


class ASRStage(PipelineStage):
    """
    Automatic Speech Recognition Stage.

    Transcribes speech audio to text using Whisper, or uses a client-provided
    transcript from the mobile app's on-device ASR (Phase 4 hybrid path).

    Behavior controlled by settings.transcript_source:
      "server" — always run Whisper (ignore client transcripts)
      "client" — use client transcript only (skip Whisper)
      "both"   — prefer client transcript if available, fallback to Whisper

    Timing: The mobile Whisper tiny inference (~300-500ms) guarantees that
    the client transcript arrives AFTER the server's SPEECH_END event. To
    handle this, process() waits up to hybrid_transcript_timeout_ms for a
    client transcript before falling back to server Whisper.

    Transcripts are stored in a FIFO queue per ride_id to handle rapid
    sequential speech segments correctly.
    """

    def __init__(self, model: Optional[WhisperASR] = None):
        super().__init__("asr")
        self.model = model or WhisperASR(
            model_size=settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
            language=settings.whisper_language,
        )
        # FIFO queue of client transcripts per ride_id.
        # Mobile may send multiple transcripts between server SPEECH_END events.
        self._client_transcripts: dict[str, list[str]] = {}
        # Signaling events: set when a new transcript arrives for a ride_id.
        # process() awaits these when the queue is empty.
        self._transcript_events: dict[str, asyncio.Event] = {}

    def set_client_transcript(self, ride_id: str, text: str) -> None:
        """Store a client-provided transcript for a ride.

        Called by the WebSocket handler when the mobile sends a
        ``client_transcript`` message. Appends to a FIFO queue so
        sequential speech segments are consumed in order.
        """
        if ride_id not in self._client_transcripts:
            self._client_transcripts[ride_id] = []
        self._client_transcripts[ride_id].append(text)

        # Wake up any waiting process() call for this ride.
        event = self._transcript_events.get(ride_id)
        if event:
            event.set()

        logger.debug(
            f"ASR: stored client transcript for ride {ride_id} "
            f"(queue depth: {len(self._client_transcripts[ride_id])})"
        )

    def _pop_client_transcript(self, ride_id: str) -> Optional[str]:
        """Pop the oldest client transcript for a ride (FIFO)."""
        queue = self._client_transcripts.get(ride_id, [])
        if queue:
            text = queue.pop(0)
            if not queue:
                del self._client_transcripts[ride_id]
            return text
        return None

    async def _wait_for_client_transcript(
        self, ride_id: str, timeout_s: float
    ) -> Optional[str]:
        """Wait for a client transcript, with timeout.

        Returns the transcript text if one arrives within timeout_s,
        or None on timeout.
        """
        # Check immediately first (transcript may have arrived early).
        text = self._pop_client_transcript(ride_id)
        if text:
            return text

        # Wait for signal from set_client_transcript().
        event = asyncio.Event()
        self._transcript_events[ride_id] = event
        try:
            await asyncio.wait_for(event.wait(), timeout=timeout_s)
            return self._pop_client_transcript(ride_id)
        except asyncio.TimeoutError:
            return None
        finally:
            self._transcript_events.pop(ride_id, None)

    async def initialize(self) -> None:
        """Initialize the ASR stage.

        Whisper loading strategy based on transcript_source:
          "server" — eager-load (always needed)
          "both"   — deferred (lazy-load on first fallback, saves 2.5GB VRAM)
          "client" — skip entirely (never runs Whisper)

        Lazy loading works because WhisperASR.transcribe() calls
        ensure_loaded() which triggers load() on first use.
        """
        if settings.transcript_source == "server":
            # Always need Whisper — load now.
            await self.model.load()
            logger.info("ASR stage initialized (Whisper eager-loaded)")
        elif settings.transcript_source == "both":
            # Prefer mobile transcripts; Whisper is fallback.
            # Defer loading to save ~2.5GB VRAM until actually needed.
            logger.info(
                "ASR stage initialized (Whisper deferred — will lazy-load "
                "on first fallback if mobile transcript times out)"
            )
        else:
            # transcript_source="client" — Whisper never used.
            logger.info(
                "ASR stage initialized (Whisper skipped — "
                "transcript_source='client')"
            )

    async def process(self, event: PipelineEvent) -> Optional[PipelineEvent]:
        """
        Transcribe speech audio.

        For hybrid/client modes, waits up to hybrid_transcript_timeout_ms
        for the mobile to send a transcript (mobile Whisper tiny takes
        ~300-500ms + network latency). Falls back to server Whisper
        if timeout expires (in "both" mode) or skips (in "client" mode).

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

            ride_id = event.ride_id

            # --- Phase 4: Wait for client-provided transcript ---
            client_text = None
            if ride_id and settings.transcript_source in ("client", "both"):
                timeout_s = settings.hybrid_transcript_timeout_ms / 1000.0
                client_text = await self._wait_for_client_transcript(
                    ride_id, timeout_s
                )

            if client_text and client_text.strip():
                # Use mobile transcript — skip server Whisper inference.
                logger.info(
                    f"ASR: using client transcript (saved ~{duration:.1f}s Whisper): "
                    f"\"{client_text.strip()}\"",
                    extra={"ride_id": ride_id, "source": "client"},
                )

                segment = TranscriptSegment(
                    text=client_text.strip(),
                    start_time=start_time,
                    end_time=end_time,
                    language="hi",
                    confidence=0.85,
                )

                return PipelineEvent(
                    event_type=EventType.TRANSCRIPT,
                    data=segment,
                    ride_id=event.ride_id,
                    metadata={
                        **event.metadata,
                        "asr_inference_ms": 0.0,
                        "asr_source": "client",
                        "audio_duration": duration,
                    },
                )

            # --- Client-only mode with no transcript: skip ---
            if settings.transcript_source == "client":
                logger.debug(
                    "ASR: no client transcript within timeout and source=client, "
                    "skipping"
                )
                return None

            # --- Server Whisper fallback (transcript_source="both") ---
            logger.debug(
                f"ASR: no client transcript within "
                f"{settings.hybrid_transcript_timeout_ms}ms, "
                f"falling back to server Whisper"
            )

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
                    "asr_source": "server",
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
        # Map speaker_id → (embedding, role)
        self._speaker_profiles: dict[str, tuple[np.ndarray, SpeakerRole]] = {}

    async def initialize(self) -> None:
        """Initialize the speaker encoder."""
        await self.model.load()
        logger.info("RVFM stage initialized")

    def register_speaker(
        self,
        speaker_id: str,
        embedding: np.ndarray,
        role: SpeakerRole = SpeakerRole.UNKNOWN,
    ) -> None:
        """Register a speaker profile for matching.

        Args:
            speaker_id: Speaker ID from the database
            embedding: 192-dim ECAPA-TDNN embedding
            role: Speaker role (PASSENGER, DRIVER, UNKNOWN)
        """
        self._speaker_profiles[speaker_id] = (embedding, role)
        logger.info(f"Registered speaker: {speaker_id} (role={role.value})")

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

            # Snapshot profiles for safe iteration (clear_speakers may be
            # called concurrently from the WS disconnect handler).
            profiles_snapshot = dict(self._speaker_profiles)

            # Skip if no speakers registered
            if not profiles_snapshot:
                return PipelineEvent(
                    event_type=EventType.SPEAKER_IDENTIFIED,
                    data={
                        "speaker_id": None,
                        "speaker_role": SpeakerRole.UNKNOWN,
                        "similarity": 0.0,
                        "is_passenger": False,
                    },
                    ride_id=event.ride_id,
                    metadata=event.metadata,
                )

            # Build embedding-only dict for match_speaker
            embeddings_only = {
                sid: emb for sid, (emb, _role) in profiles_snapshot.items()
            }

            # Match speaker
            speaker_id, similarity = await self.model.match_speaker(
                audio,
                embeddings_only,
                threshold=settings.speaker_similarity_threshold,
            )

            # Look up role from stored profile (not from event metadata)
            speaker_role = SpeakerRole.UNKNOWN
            if speaker_id and speaker_id in profiles_snapshot:
                _, speaker_role = profiles_snapshot[speaker_id]

            is_passenger = speaker_role == SpeakerRole.PASSENGER

            return PipelineEvent(
                event_type=EventType.SPEAKER_IDENTIFIED,
                data={
                    "speaker_id": speaker_id,
                    "speaker_role": speaker_role,
                    "similarity": similarity,
                    "is_passenger": is_passenger,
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
    Supports multiple backends: hingbert (BERT), llama (Ollama LLM).
    Controlled by settings.classifier_backend.
    """

    def __init__(self, model=None):
        super().__init__("classifier")
        if model is not None:
            self.model = model
        elif settings.classifier_backend == "llama":
            from src.models.llama_classifier import LlamaClassifier
            self.model = LlamaClassifier(
                model_name=settings.llama_model_name,
                ollama_url=settings.ollama_url,
                device=settings.classifier_device,
            )
        else:
            self.model = HingBERTClassifier(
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
                speaker_role=segment.speaker_role,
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
                # Schedule cleanup to prevent memory leak if no transcript arrives
                asyncio.create_task(self._cleanup_pending_speaker(key))
                return None

        return event

    async def _cleanup_pending_speaker(
        self,
        key: str,
        timeout: float = 2.0,
    ) -> None:
        """Remove orphaned pending speaker entry after timeout.

        If RVFM identifies a speaker but no matching transcript arrives
        (e.g. ASR returned None for short audio), the entry would leak.
        """
        await asyncio.sleep(timeout)
        removed = self._pending_speakers.pop(key, None)
        if removed:
            logger.debug(f"Aggregator: cleaned up orphaned speaker entry: {key}")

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
