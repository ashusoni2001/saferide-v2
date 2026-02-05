"""
Test script to send audio data to WebSocket.
This bypasses the mobile app to test the backend pipeline directly.

Option 1: Use a real audio file (if available)
Option 2: Generate speech-like audio with realistic formants
"""
import asyncio
import websockets
import numpy as np
import base64
import json
import os

def generate_speech_like_audio(duration_ms: int, sample_rate: int = 16000) -> np.ndarray:
    """
    Generate audio that's more likely to be detected as speech by VAD.
    Uses formant synthesis to create vowel-like sounds.
    """
    num_samples = int(sample_rate * duration_ms / 1000)
    t = np.linspace(0, duration_ms / 1000, num_samples)

    # Fundamental frequency (pitch) - human voice range
    f0 = 150 + np.sin(2 * np.pi * 3 * t) * 30  # Varying pitch

    # Generate glottal pulse train (simplified)
    audio = np.zeros(num_samples)

    # Formant frequencies for vowel 'a' (typical speech)
    formants = [800, 1200, 2500]  # F1, F2, F3

    for i, formant in enumerate(formants):
        bandwidth = 100 + i * 50
        amplitude = 1.0 / (i + 1)
        # Add formant as damped sinusoid
        audio += amplitude * np.sin(2 * np.pi * formant * t) * np.exp(-bandwidth * t % 0.01)

    # Add some noise and variation
    audio += 0.1 * np.random.randn(num_samples)

    # Apply amplitude envelope (speech-like)
    envelope = np.ones(num_samples)
    attack = int(0.02 * sample_rate)
    release = int(0.02 * sample_rate)
    envelope[:attack] = np.linspace(0, 1, attack)
    envelope[-release:] = np.linspace(1, 0, release)
    audio *= envelope

    # Normalize
    audio = audio / np.max(np.abs(audio)) * 0.8

    return audio


async def test_with_file(ws, file_path: str, sample_rate: int = 16000):
    """Test with a real audio file."""
    import wave

    try:
        with wave.open(file_path, 'rb') as wf:
            frames = wf.readframes(wf.getnframes())
            audio_data = np.frombuffer(frames, dtype=np.int16)
            file_sample_rate = wf.getframerate()

        print(f"Loaded audio file: {len(audio_data)} samples at {file_sample_rate}Hz")

        # Split into chunks and send
        chunk_size = int(sample_rate * 0.1)  # 100ms chunks
        for i in range(0, len(audio_data), chunk_size):
            chunk = audio_data[i:i+chunk_size]
            if len(chunk) < chunk_size:
                chunk = np.pad(chunk, (0, chunk_size - len(chunk)))

            message = {
                "type": "audio_chunk",
                "audio_base64": base64.b64encode(chunk.tobytes()).decode('utf-8'),
                "sequence": i // chunk_size,
                "sample_rate": sample_rate,
            }
            await ws.send(json.dumps(message))

            if (i // chunk_size) % 10 == 0:
                print(f"Sent chunk #{i // chunk_size}")

            await asyncio.sleep(0.1)

        return True
    except Exception as e:
        print(f"Could not load audio file: {e}")
        return False


async def test_audio_stream():
    """Send audio to WebSocket for testing."""
    ride_id = "test-ride-001"
    ws_url = f"ws://localhost:8000/ws/audio/{ride_id}"

    print(f"Connecting to {ws_url}...")

    try:
        async with websockets.connect(ws_url) as ws:
            print("Connected!")

            # Consume connection message
            try:
                response = await asyncio.wait_for(ws.recv(), timeout=1.0)
                data = json.loads(response)
                print(f"  <- {data.get('type', 'unknown')}: {data.get('status', '')}")
            except asyncio.TimeoutError:
                pass

            # Try to use a real audio file first
            test_files = [
                "test_audio.wav",
                "tests/data/speech.wav",
                "../test_speech.wav",
            ]

            file_used = False
            for test_file in test_files:
                if os.path.exists(test_file):
                    print(f"\nUsing audio file: {test_file}")
                    file_used = await test_with_file(ws, test_file)
                    break

            if not file_used:
                print("\nNo audio file found. Using synthesized speech-like audio...")
                print("Note: Synthesized audio may not trigger VAD reliably.")
                print("For best results, use a real speech recording.")

                sample_rate = 16000
                chunk_duration_ms = 100

                # Send 10 seconds of speech-like audio
                for seq in range(100):
                    audio = generate_speech_like_audio(chunk_duration_ms, sample_rate)
                    audio_int16 = (audio * 32767).astype(np.int16)

                    message = {
                        "type": "audio_chunk",
                        "audio_base64": base64.b64encode(audio_int16.tobytes()).decode('utf-8'),
                        "sequence": seq,
                        "sample_rate": sample_rate,
                    }

                    await ws.send(json.dumps(message))

                    if seq % 20 == 0:
                        print(f"Sent chunk #{seq} ({seq * 100}ms)")

                    # Check for responses
                    try:
                        response = await asyncio.wait_for(ws.recv(), timeout=0.01)
                        data = json.loads(response)
                        msg_type = data.get('type', 'unknown')
                        if msg_type == 'transcript':
                            print(f"  <- TRANSCRIPT: {data.get('text', '')}")
                        elif msg_type == 'threat_alert':
                            print(f"  <- THREAT: {data.get('level', '')} - {data.get('score', 0):.2f}")
                        else:
                            print(f"  <- {msg_type}: {data}")
                    except asyncio.TimeoutError:
                        pass

                    await asyncio.sleep(0.1)

            print("\nWaiting for pipeline responses...")

            # Wait for responses (pipeline may have latency)
            for _ in range(50):
                try:
                    response = await asyncio.wait_for(ws.recv(), timeout=0.5)
                    data = json.loads(response)
                    msg_type = data.get('type', 'unknown')
                    if msg_type == 'transcript':
                        print(f"  <- TRANSCRIPT: {data.get('text', '')} (speaker: {data.get('speaker_role', 'unknown')})")
                    elif msg_type == 'threat_alert':
                        print(f"  <- THREAT: {data.get('level', '')} score={data.get('score', 0):.2f}")
                    elif msg_type == 'error':
                        print(f"  <- ERROR: {data.get('error', '')}")
                    else:
                        print(f"  <- {msg_type}")
                except asyncio.TimeoutError:
                    pass

            print("\nTest complete!")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


async def check_pipeline_status():
    """Check pipeline status via health endpoint."""
    import aiohttp

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("http://localhost:8000/health") as resp:
                data = await resp.json()
                print("\n=== Pipeline Status ===")
                print(f"Pipeline running: {data['components']['pipeline']['status']}")
                print(f"Models:")
                for model, info in data['components']['models'].items():
                    print(f"  - {model}: {info['status']}")
                print()
    except Exception as e:
        print(f"Could not check pipeline status: {e}")


if __name__ == "__main__":
    print("=== SafeRide Audio Pipeline Test ===\n")
    asyncio.run(check_pipeline_status())
    asyncio.run(test_audio_stream())
