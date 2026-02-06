"""
WebSocket API Router

Real-time audio streaming and pipeline results.

Implements:
- P4-017: WebSocket connection handler
- P4-018: Audio stream receiver
- P4-019: Connect WebSocket to pipeline
- P4-020: Result broadcaster
- P4-021: Handle connection lifecycle
- P4-022: Reconnection handling
"""

import asyncio
import base64
import json
from datetime import datetime
from typing import Optional, Dict, Any
from dataclasses import dataclass, field

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from starlette.websockets import WebSocketState

from src.core import get_logger, settings
from src.core.types import (
    EventType,
    ThreatLevel,
    SpeakerRole,
    TranscriptSegment,
    ThreatAssessment,
)

logger = get_logger(__name__)

router = APIRouter()


@dataclass
class ConnectionState:
    """State for a WebSocket connection."""

    websocket: WebSocket
    user_id: str
    ride_id: Optional[str] = None
    connected_at: float = field(default_factory=lambda: datetime.now().timestamp())
    last_audio_at: Optional[float] = None
    chunks_received: int = 0
    transcripts_sent: int = 0
    errors: int = 0
    is_streaming: bool = False


class ConnectionManager:
    """
    Manages WebSocket connections and message broadcasting.

    Handles:
    - Connection tracking per ride
    - Broadcasting results to connected clients
    - Connection health monitoring
    """

    def __init__(self):
        # Map of ride_id -> list of connections
        self._connections: Dict[str, list[ConnectionState]] = {}
        # Map of websocket -> connection state
        self._states: Dict[WebSocket, ConnectionState] = {}
        # Pipeline reference (set during app startup)
        self._pipeline = None

    def set_pipeline(self, pipeline):
        """Set the pipeline orchestrator reference."""
        self._pipeline = pipeline

    async def connect(
        self,
        websocket: WebSocket,
        user_id: str,
        ride_id: Optional[str] = None,
    ) -> ConnectionState:
        """
        Accept a new WebSocket connection.

        Args:
            websocket: The WebSocket instance
            user_id: User ID from auth
            ride_id: Optional ride ID to join

        Returns:
            ConnectionState for this connection
        """
        await websocket.accept()

        state = ConnectionState(
            websocket=websocket,
            user_id=user_id,
            ride_id=ride_id,
        )

        self._states[websocket] = state

        if ride_id:
            if ride_id not in self._connections:
                self._connections[ride_id] = []
            self._connections[ride_id].append(state)

        logger.info(
            f"WebSocket connected",
            extra={
                "user_id": user_id,
                "ride_id": ride_id,
            },
        )

        # Send connection confirmation
        await self.send_message(
            websocket,
            {
                "type": "connection_status",
                "status": "connected",
                "ride_id": ride_id,
                "timestamp": datetime.now().timestamp(),
            },
        )

        return state

    async def disconnect(self, websocket: WebSocket):
        """Handle WebSocket disconnection."""
        state = self._states.pop(websocket, None)

        if state and state.ride_id:
            connections = self._connections.get(state.ride_id, [])
            self._connections[state.ride_id] = [
                c for c in connections if c.websocket != websocket
            ]

            # Clean up empty ride connections
            if not self._connections[state.ride_id]:
                del self._connections[state.ride_id]

        if state:
            logger.info(
                f"WebSocket disconnected",
                extra={
                    "user_id": state.user_id,
                    "ride_id": state.ride_id,
                    "chunks_received": state.chunks_received,
                    "transcripts_sent": state.transcripts_sent,
                },
            )

    async def send_message(self, websocket: WebSocket, message: dict):
        """Send a JSON message to a WebSocket."""
        try:
            if websocket.client_state == WebSocketState.CONNECTED:
                await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Failed to send WebSocket message: {e}")

    async def broadcast_to_ride(self, ride_id: str, message: dict):
        """Broadcast a message to all connections for a ride."""
        connections = self._connections.get(ride_id, [])
        for state in connections:
            await self.send_message(state.websocket, message)

    async def handle_audio_chunk(
        self,
        websocket: WebSocket,
        audio_base64: str,
        sequence: int,
        sample_rate: int = 16000,
    ):
        """
        Process received audio chunk.

        Args:
            websocket: Source WebSocket
            audio_base64: Base64 encoded audio
            sequence: Chunk sequence number
            sample_rate: Audio sample rate
        """
        state = self._states.get(websocket)
        if not state:
            return

        if not state.ride_id:
            await self.send_message(
                websocket,
                {
                    "type": "error",
                    "error": "No ride associated with connection",
                    "code": "NO_RIDE",
                },
            )
            return

        try:
            # Decode audio
            audio_bytes = base64.b64decode(audio_base64)

            # Update state
            state.chunks_received += 1
            state.last_audio_at = datetime.now().timestamp()
            state.is_streaming = True

            # Send to pipeline if available
            if self._pipeline and self._pipeline.is_running:
                await self._pipeline.process_audio(
                    audio_data=audio_bytes,
                    sample_rate=sample_rate,
                    ride_id=state.ride_id,
                )
            else:
                logger.warning("Pipeline not running, audio discarded")

        except Exception as e:
            state.errors += 1
            logger.error(f"Error processing audio chunk: {e}")
            await self.send_message(
                websocket,
                {
                    "type": "error",
                    "error": str(e),
                    "code": "AUDIO_PROCESSING_ERROR",
                },
            )

    async def send_transcript(
        self,
        ride_id: str,
        transcript: TranscriptSegment,
    ):
        """
        Send transcript to all connections for a ride.

        Args:
            ride_id: Ride ID
            transcript: Transcript segment
        """
        message = {
            "type": "transcript",
            "text": transcript.text,
            "speaker_id": transcript.speaker_id,
            "speaker_role": transcript.speaker_role.value,
            "confidence": transcript.confidence,
            "start_time": transcript.start_time,
            "end_time": transcript.end_time,
            "language": transcript.language,
            "is_final": transcript.is_final,
            "timestamp": datetime.now().timestamp(),
        }

        await self.broadcast_to_ride(ride_id, message)

        logger.info(
            f"[TRANSCRIPT] [{transcript.speaker_role.value}] {transcript.text}",
            extra={"ride_id": ride_id, "confidence": transcript.confidence, "language": transcript.language},
        )

        # Update stats
        for state in self._connections.get(ride_id, []):
            state.transcripts_sent += 1

    async def send_threat_alert(
        self,
        ride_id: str,
        assessment: ThreatAssessment,
    ):
        """
        Send threat alert to all connections for a ride.

        Args:
            ride_id: Ride ID
            assessment: Threat assessment
        """
        message = {
            "type": "threat_alert",
            "level": assessment.level.value,
            "score": assessment.score,
            "confidence": assessment.confidence,
            "categories": assessment.categories,
            "keywords_detected": assessment.keywords_detected,
            "transcript": assessment.transcript,
            "countdown_seconds": 30,  # Default countdown
            "timestamp": datetime.now().timestamp(),
        }

        await self.broadcast_to_ride(ride_id, message)

        logger.warning(
            f"[THREAT] level={assessment.level.value} score={assessment.score:.3f} "
            f"categories={assessment.categories} transcript=\"{assessment.transcript or ''}\"",
            extra={
                "ride_id": ride_id,
                "level": assessment.level.value,
                "score": assessment.score,
            },
        )

    def get_connection_stats(self) -> dict:
        """Get statistics about current connections."""
        total_connections = len(self._states)
        active_rides = len(self._connections)
        total_chunks = sum(s.chunks_received for s in self._states.values())
        total_transcripts = sum(s.transcripts_sent for s in self._states.values())

        return {
            "total_connections": total_connections,
            "active_rides": active_rides,
            "total_chunks_received": total_chunks,
            "total_transcripts_sent": total_transcripts,
        }


# Global connection manager instance
manager = ConnectionManager()


@router.websocket("/audio/{ride_id}")
async def websocket_audio_endpoint(
    websocket: WebSocket,
    ride_id: str,
    token: Optional[str] = Query(None),
):
    """
    WebSocket endpoint for real-time audio streaming.

    Message Protocol:
    - Client sends: {"type": "audio_chunk", "audio_base64": "...", "sequence": N}
    - Server sends: {"type": "transcript", ...} or {"type": "threat_alert", ...}

    Connection Flow:
    1. Client connects with ride_id and auth token
    2. Server accepts and sends connection_status
    3. Client starts streaming audio chunks
    4. Server processes and sends transcripts/alerts
    5. Client can send "stop_streaming" to pause
    6. Connection closes on disconnect or ride end
    """
    # Authenticate
    user_id = await _authenticate_websocket(token)
    if not user_id:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # TODO: Validate ride_id belongs to user
    # For now, trust the token

    # Connect
    state = await manager.connect(websocket, user_id, ride_id)

    try:
        while True:
            # Receive message
            try:
                data = await websocket.receive_json()
            except json.JSONDecodeError:
                await manager.send_message(
                    websocket,
                    {
                        "type": "error",
                        "error": "Invalid JSON",
                        "code": "INVALID_JSON",
                    },
                )
                continue

            msg_type = data.get("type")

            if msg_type == "audio_chunk":
                await manager.handle_audio_chunk(
                    websocket=websocket,
                    audio_base64=data.get("audio_base64", ""),
                    sequence=data.get("sequence", 0),
                    sample_rate=data.get("sample_rate", 16000),
                )

            elif msg_type == "stop_streaming":
                state.is_streaming = False
                await manager.send_message(
                    websocket,
                    {
                        "type": "streaming_status",
                        "streaming": False,
                        "timestamp": datetime.now().timestamp(),
                    },
                )

            elif msg_type == "start_streaming":
                state.is_streaming = True
                await manager.send_message(
                    websocket,
                    {
                        "type": "streaming_status",
                        "streaming": True,
                        "timestamp": datetime.now().timestamp(),
                    },
                )

            elif msg_type == "ping":
                await manager.send_message(
                    websocket,
                    {
                        "type": "pong",
                        "timestamp": datetime.now().timestamp(),
                    },
                )

            else:
                await manager.send_message(
                    websocket,
                    {
                        "type": "error",
                        "error": f"Unknown message type: {msg_type}",
                        "code": "UNKNOWN_MESSAGE",
                    },
                )

    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        await manager.disconnect(websocket)


@router.websocket("/events/{ride_id}")
async def websocket_events_endpoint(
    websocket: WebSocket,
    ride_id: str,
    token: Optional[str] = Query(None),
):
    """
    WebSocket endpoint for receiving events only (no audio upload).

    Useful for secondary devices or monitoring dashboards.
    """
    # Authenticate
    user_id = await _authenticate_websocket(token)
    if not user_id:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Connect (receive-only)
    state = await manager.connect(websocket, user_id, ride_id)

    try:
        while True:
            # Just keep connection alive, handle pings
            data = await websocket.receive_json()

            if data.get("type") == "ping":
                await manager.send_message(
                    websocket,
                    {
                        "type": "pong",
                        "timestamp": datetime.now().timestamp(),
                    },
                )

    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"WebSocket events error: {e}")
    finally:
        await manager.disconnect(websocket)


async def _authenticate_websocket(token: Optional[str]) -> Optional[str]:
    """
    Authenticate WebSocket connection from token.

    Args:
        token: JWT or session token

    Returns:
        User ID if authenticated, None otherwise
    """
    if not token:
        # Development mode bypass
        if settings.is_development:
            return "test-user-id"
        return None

    # Development mode: token is user_id
    if settings.is_development:
        return token

    # TODO: Implement proper JWT validation
    # try:
    #     payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    #     return payload["user_id"]
    # except:
    #     return None

    return None


# ===========================================
# Pipeline Integration Functions
# ===========================================

def setup_pipeline_callbacks(pipeline):
    """
    Configure pipeline callbacks to broadcast results via WebSocket.

    Call this during app startup after pipeline is created.
    """
    manager.set_pipeline(pipeline)

    def on_transcript(segment: TranscriptSegment):
        """Handle transcript from pipeline."""
        # Get ride_id from segment metadata or context
        ride_id = getattr(segment, "ride_id", None)
        if ride_id:
            asyncio.create_task(manager.send_transcript(ride_id, segment))

    def on_threat(assessment: ThreatAssessment):
        """Handle threat alert from pipeline."""
        # Get ride_id from assessment metadata
        ride_id = getattr(assessment, "ride_id", None)
        if ride_id:
            asyncio.create_task(manager.send_threat_alert(ride_id, assessment))

    def on_error(error: Exception):
        """Handle pipeline error."""
        logger.error(f"Pipeline error: {error}")

    # Register callbacks
    pipeline.on_transcript = on_transcript
    pipeline.on_threat = on_threat
    pipeline.on_error = on_error

    logger.info("Pipeline WebSocket callbacks configured")


def get_connection_manager() -> ConnectionManager:
    """Get the global connection manager instance."""
    return manager
