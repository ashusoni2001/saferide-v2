# SafeRide V2 - API Testing Guide

> **Last Updated:** February 24, 2026
> **Backend Version:** 2.1.0
> **Base URL:** `http://localhost:8000`

---

## Table of Contents

1. [Getting Started](#1-getting-started)
2. [Authentication](#2-authentication)
3. [Core Endpoints](#3-core-endpoints)
4. [Rides API](#4-rides-api)
5. [Speakers API](#5-speakers-api)
6. [Alerts API](#6-alerts-api)
7. [Emergency Contacts API](#7-emergency-contacts-api)
8. [WebSocket Endpoints](#8-websocket-endpoints)
9. [Testing Workflows](#9-testing-workflows)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. Getting Started

### 1.1 Start the Backend Server

```bash
cd E:/ML_WORK/ML_WORK/SafeRide-V2/backend
conda activate saferide
python -m src.main
```

### 1.2 Access Swagger UI

Open your browser and navigate to:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### 1.3 Development Mode

In development mode (`ENVIRONMENT=development` in `.env`), authentication is bypassed:
- No Bearer token required
- Requests use `test-user-id` as the default user
- All endpoints are accessible

---

## 2. Authentication

### 2.1 Development Mode (No Auth Required)

Simply make requests without any Authorization header. The system will use `test-user-id`.

### 2.2 With Token (Optional in Development)

If you want to simulate different users, pass a Bearer token:

```
Authorization: Bearer your-custom-user-id
```

The token value becomes the user ID in development mode.

---

## 3. Core Endpoints

### 3.1 Root Endpoint

**GET** `/`

Returns service information.

**Test in Swagger:**
1. Click on `GET /`
2. Click "Try it out"
3. Click "Execute"

**Expected Response:**
```json
{
  "service": "SafeRide V2",
  "version": "2.0.0",
  "status": "running",
  "environment": "development"
}
```

---

### 3.2 Health Check

**GET** `/health`

Returns health status of all components.

**Test in Swagger:**
1. Click on `GET /health`
2. Click "Try it out"
3. Click "Execute"

**Expected Response:**
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "components": {
    "api": {"status": "up"},
    "database": {"status": "configured"},
    "redis": {"status": "not_configured"},
    "pipeline": {"status": "not_initialized"},
    "models": {
      "vad": {"status": "not_loaded"},
      "asr": {"status": "not_loaded"},
      "speaker_encoder": {"status": "not_loaded"},
      "classifier": {"status": "not_loaded"},
      "noise_reduction": {"status": "not_loaded"}
    },
    "websocket": {
      "status": "up",
      "connections": 0,
      "active_rides": 0
    }
  }
}
```

---

### 3.3 Configuration (Development Only)

**GET** `/config`

Returns non-sensitive configuration values.

**Expected Response:**
```json
{
  "audio": {
    "sample_rate": 16000,
    "channels": 1,
    "chunk_ms": 100
  },
  "models": {
    "vad": "silero",
    "whisper": "small",
    "speaker": "ecapa_tdnn",
    "classifier": "hingbert"
  },
  "pipeline": {
    "max_queue_size": 100,
    "timeout_ms": 5000,
    "noise_reduction": true,
    "parallel_processing": true
  }
}
```

---

## 4. Rides API

Base path: `/api/v1/rides`

### 4.1 Create a Ride

**POST** `/api/v1/rides`

Creates a new ride session.

**Test in Swagger:**
1. Click on `POST /api/v1/rides`
2. Click "Try it out"
3. Enter request body:

```json
{
  "vehicle_info": {
    "license_plate": "MH01AB1234",
    "make": "Maruti",
    "model": "Swift",
    "color": "White"
  },
  "start_location": {
    "latitude": 19.0760,
    "longitude": 72.8777,
    "address": "Mumbai, Maharashtra"
  }
}
```

4. Click "Execute"

**Expected Response (201 Created):**
```json
{
  "id": "uuid-string",
  "user_id": "test-user-id",
  "status": "pending",
  "passenger_speaker_id": null,
  "driver_speaker_id": null,
  "start_location": {...},
  "vehicle_info": {...},
  "created_at": "2026-02-02T10:00:00Z",
  ...
}
```

**Save the `id` value for subsequent tests!**

---

### 4.2 List Rides

**GET** `/api/v1/rides`

Get paginated list of user's rides.

**Query Parameters:**
- `status` (optional): Filter by status (`pending`, `active`, `completed`, etc.)
- `skip` (default: 0): Number of records to skip
- `limit` (default: 20): Maximum records to return

**Test in Swagger:**
1. Click on `GET /api/v1/rides`
2. Click "Try it out"
3. Optionally set `status` filter
4. Click "Execute"

**Expected Response:**
```json
{
  "rides": [
    {
      "id": "ride-uuid",
      "status": "pending",
      ...
    }
  ],
  "total": 1,
  "skip": 0,
  "limit": 20
}
```

---

### 4.3 Get Ride by ID

**GET** `/api/v1/rides/{ride_id}`

Get details of a specific ride.

**Test in Swagger:**
1. Click on `GET /api/v1/rides/{ride_id}`
2. Click "Try it out"
3. Enter the ride ID from step 4.1
4. Click "Execute"

---

### 4.4 Start a Ride

**POST** `/api/v1/rides/{ride_id}/start`

Starts a pending ride. Changes status from `pending` to `active`.

**Test in Swagger:**
1. Click on `POST /api/v1/rides/{ride_id}/start`
2. Click "Try it out"
3. Enter the ride ID
4. Click "Execute"

**Expected Response:**
```json
{
  "id": "ride-uuid",
  "status": "active",
  "actual_start": "2026-02-02T10:05:00Z",
  ...
}
```

---

### 4.5 Update a Ride

**PUT** `/api/v1/rides/{ride_id}`

Update ride details or status.

**Test in Swagger:**
1. Click on `PUT /api/v1/rides/{ride_id}`
2. Click "Try it out"
3. Enter ride ID and request body:

```json
{
  "current_location": {
    "latitude": 19.0800,
    "longitude": 72.8800,
    "address": "Updated location"
  }
}
```

4. Click "Execute"

---

### 4.6 End/Delete a Ride

**DELETE** `/api/v1/rides/{ride_id}`

Ends or cancels a ride based on current status.

**Test in Swagger:**
1. Click on `DELETE /api/v1/rides/{ride_id}`
2. Click "Try it out"
3. Enter ride ID
4. Click "Execute"

**Expected Behavior:**
- `active` ride → `completed`
- `pending` ride → `cancelled`

---

### 4.7 Get Active Ride

**GET** `/api/v1/rides/active/current`

Get the user's currently active ride.

**Test in Swagger:**
1. Click on `GET /api/v1/rides/active/current`
2. Click "Try it out"
3. Click "Execute"

**Expected Response:**
- Returns the active ride object if one exists
- Returns `null` if no active ride

---

## 5. Speakers API

Base path: `/api/v1/speakers`

### 5.1 Create a Speaker Profile

**POST** `/api/v1/speakers`

Create a new speaker profile for voice enrollment.

**Test in Swagger:**
1. Click on `POST /api/v1/speakers`
2. Click "Try it out"
3. Enter request body:

```json
{
  "role": "passenger",
  "name": "Test Passenger"
}
```

4. Click "Execute"

**Expected Response (201 Created):**
```json
{
  "id": "speaker-uuid",
  "user_id": "test-user-id",
  "role": "passenger",
  "name": "Test Passenger",
  "is_enrolled": false,
  "enrollment_audio_duration": null,
  "enrollment_samples_count": 0,
  "created_at": "2026-02-02T10:00:00Z"
}
```

**Save the `id` value for enrollment!**

---

### 5.2 List Speakers

**GET** `/api/v1/speakers`

Get all speaker profiles for the current user.

**Query Parameters:**
- `role` (optional): Filter by role (`passenger`, `driver`)

**Test in Swagger:**
1. Click on `GET /api/v1/speakers`
2. Click "Try it out"
3. Click "Execute"

---

### 5.3 Get Speaker by ID

**GET** `/api/v1/speakers/{speaker_id}`

Get details of a specific speaker profile.

---

### 5.4 Enroll Speaker with Base64 Audio

**POST** `/api/v1/speakers/{speaker_id}/enroll`

Submit audio sample for speaker enrollment.

**Request Body:**
```json
{
  "audio_base64": "<base64-encoded-audio-data>",
  "audio_duration": 5.0,
  "sample_rate": 16000
}
```

**Note:** Audio should be:
- 16-bit PCM format
- 16kHz sample rate
- Mono channel
- 3-5 seconds of clear speech

**Generating Test Audio (Python):**
```python
import base64
import numpy as np

# Generate 3 seconds of test audio (sine wave)
sample_rate = 16000
duration = 3.0
t = np.linspace(0, duration, int(sample_rate * duration))
audio = (np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)
audio_base64 = base64.b64encode(audio.tobytes()).decode()

print(f"Audio base64 (first 100 chars): {audio_base64[:100]}...")
print(f"Duration: {duration}s, Sample rate: {sample_rate}")
```

---

### 5.5 Enroll Speaker with Audio File

**POST** `/api/v1/speakers/{speaker_id}/enroll/audio`

Upload audio file for enrollment (multipart form).

**Test in Swagger:**
1. Click on `POST /api/v1/speakers/{speaker_id}/enroll/audio`
2. Click "Try it out"
3. Enter speaker ID
4. Upload a WAV file (16kHz, mono recommended)
5. Click "Execute"

---

### 5.6 Clear Enrollment

**DELETE** `/api/v1/speakers/{speaker_id}/enrollment`

Clear speaker's voice enrollment (requires re-enrollment).

---

### 5.7 Delete Speaker

**DELETE** `/api/v1/speakers/{speaker_id}`

Permanently delete a speaker profile.

---

## 6. Alerts API

Base path: `/api/v1/rides/{ride_id}/alert`

**Prerequisites:** Must have an active ride first.

### 6.1 Trigger Alert

**POST** `/api/v1/rides/{ride_id}/alert`

Manually trigger an alert for a ride.

**Test in Swagger:**
1. First create and start a ride (see section 4)
2. Click on `POST /api/v1/rides/{ride_id}/alert`
3. Click "Try it out"
4. Enter ride ID and request body:

```json
{
  "threat_level": "high",
  "reason": "Manual test alert",
  "location": {
    "latitude": 19.0760,
    "longitude": 72.8777
  }
}
```

5. Click "Execute"

**Expected Response (201 Created):**
```json
{
  "id": "alert-uuid",
  "ride_id": "ride-uuid",
  "threat_level": "high",
  "trigger_reason": "Manual test alert",
  "is_active": true,
  "countdown_started_at": "2026-02-02T10:10:00Z",
  "countdown_seconds": 30,
  ...
}
```

---

### 6.2 Cancel Alert

**PUT** `/api/v1/rides/{ride_id}/alert/cancel`

Cancel an active alert (user confirms they are safe).

**Request Body:**
```json
{
  "reason": "False alarm - I am safe"
}
```

---

### 6.3 Get Active Alert

**GET** `/api/v1/rides/{ride_id}/alert/active`

Get the currently active alert for a ride.

---

### 6.4 List Alerts

**GET** `/api/v1/rides/{ride_id}/alerts`

Get all alerts for a ride.

**Query Parameters:**
- `active_only` (default: false): Only return active alerts
- `skip` (default: 0): Pagination offset
- `limit` (default: 50): Maximum results

---

### 6.5 Escalate to Emergency

**POST** `/api/v1/rides/{ride_id}/alert/escalate`

Escalate an active alert to emergency services.

**Warning:** In production, this would trigger emergency notifications.

---

## 7. Emergency Contacts API

> **Added:** Session 16 (February 24, 2026)

### 7.1 List Emergency Contacts

**GET** `/api/v1/users/me/emergency-contacts`

```bash
curl http://localhost:8000/api/v1/users/me/emergency-contacts
```

**Response (200):**
```json
{
    "contacts": [],
    "updated_at": "2026-02-24T10:00:00Z"
}
```

### 7.2 Set Emergency Contacts

**PUT** `/api/v1/users/me/emergency-contacts`

```bash
curl -X PUT http://localhost:8000/api/v1/users/me/emergency-contacts \
  -H "Content-Type: application/json" \
  -d '{
    "contacts": [
      {
        "name": "Mom",
        "phone": "+919876543210",
        "relationship": "parent"
      },
      {
        "name": "Best Friend",
        "phone": "+919123456789",
        "relationship": "friend"
      }
    ]
  }'
```

**Response (200):**
```json
{
    "contacts": [
        {
            "name": "Mom",
            "phone": "+919876543210",
            "relationship": "parent"
        },
        {
            "name": "Best Friend",
            "phone": "+919123456789",
            "relationship": "friend"
        }
    ],
    "updated_at": "2026-02-24T10:05:00Z"
}
```

**Validation:**
- Maximum 5 contacts
- Phone must match E.164 pattern (`^\+?[1-9]\d{6,14}$`)
- Name: 1-100 characters
- Relationship: max 50 characters (default: "other")

### 7.3 Clear Emergency Contacts

**DELETE** `/api/v1/users/me/emergency-contacts`

```bash
curl -X DELETE http://localhost:8000/api/v1/users/me/emergency-contacts
```

**Response (200):**
```json
{
    "contacts": [],
    "updated_at": "2026-02-24T10:10:00Z"
}
```

---

## 8. WebSocket Endpoints

### 7.1 Audio Streaming

**WebSocket** `ws://localhost:8000/ws/audio/{ride_id}?token={user_id_or_jwt}`

Stream audio for real-time processing. Requires auth token as query parameter.

**Security (Session 18):**
- Token required: pass user ID or JWT as `?token=` query param
- Ride ownership validated: only the ride owner can connect
- Rate limited: max 10 WS connections per minute per user
- Dev mode: `?token=test-user-id` bypasses ride ownership check

**Testing with wscat:**
```bash
# Install wscat
npm install -g wscat

# Connect to WebSocket (dev mode — pass user ID as token)
wscat -c "ws://localhost:8000/ws/audio/your-ride-id?token=test-user-id"
```

**Message Format (JSON):**
```json
{
  "type": "audio_chunk",
  "audio_base64": "<base64-encoded-pcm16-audio>",
  "sequence": 1,
  "sample_rate": 16000
}
```

**Server Response Types:**
- `transcript`: Transcribed text
- `threat_alert`: Threat assessment
- `speaker_identified`: Speaker identification
- `connection_status` / `streaming_status`: Pipeline status
- `error`: Error message

---

### 7.2 Events Stream

**WebSocket** `ws://localhost:8000/ws/events/{ride_id}?token={user_id_or_jwt}`

Subscribe to ride events without sending audio. Same auth and ownership requirements as audio endpoint.

---

## 9. Testing Workflows

### 9.1 Complete Ride Flow

Test the full ride lifecycle:

```
1. POST /api/v1/rides               → Create ride (status: pending)
2. POST /api/v1/rides/{id}/start    → Start ride (status: active)
3. PUT /api/v1/rides/{id}           → Update location
4. POST /api/v1/rides/{id}/alert    → Trigger alert (status: alert)
5. PUT /api/v1/rides/{id}/alert/cancel → Cancel alert (status: active)
6. DELETE /api/v1/rides/{id}        → End ride (status: completed)
```

### 9.2 Speaker Enrollment Flow

```
1. POST /api/v1/speakers            → Create speaker profile
2. POST /api/v1/speakers/{id}/enroll/audio → Upload voice sample
3. GET /api/v1/speakers/{id}        → Verify is_enrolled = true
```

### 9.3 Alert Flow

```
1. Create and start a ride
2. POST /api/v1/rides/{id}/alert    → Trigger alert
3. GET /api/v1/rides/{id}/alert/active → Verify active alert
4. PUT /api/v1/rides/{id}/alert/cancel → Cancel (or let countdown expire)
```

---

## 10. Troubleshooting

### 10.1 Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| 401 Unauthorized | Missing auth in production | Use development mode or add Bearer token |
| 404 Not Found | Invalid ID | Check the ID exists |
| 409 Conflict | Active ride exists | End current ride first |
| 400 Bad Request | Invalid state transition | Check ride status before action |
| 500 Internal Error | Server error | Check server logs |

### 10.2 Server Logs

View server logs in the terminal where you started the server.

### 10.3 Database Reset

To reset the database (delete all data):

```bash
cd E:/ML_WORK/ML_WORK/SafeRide-V2/backend
rm saferide.db
python -m src.main  # Will recreate database
```

### 10.4 Common Issues

**"User already has an active ride"**
- End the existing ride first: `DELETE /api/v1/rides/{id}`

**"Cannot trigger alert for ride in status: pending"**
- Start the ride first: `POST /api/v1/rides/{id}/start`

**"No active alert to escalate"**
- Trigger an alert first: `POST /api/v1/rides/{id}/alert`

---

## Appendix A: Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 204 | No Content (successful delete) |
| 400 | Bad Request (invalid input) |
| 401 | Unauthorized |
| 403 | Forbidden (not your resource) |
| 404 | Not Found |
| 409 | Conflict (duplicate resource) |
| 500 | Internal Server Error |

---

## Appendix B: Ride Status Flow

```
pending → active → completed
   ↓        ↓
cancelled  paused → active
              ↓
           alert → active (cancelled)
              ↓
           emergency
```

---

## Appendix C: Threat Levels

| Level | Value | Description |
|-------|-------|-------------|
| safe | "safe" | No threat detected |
| low | "low" | Minor concern |
| medium | "medium" | Moderate threat |
| high | "high" | Significant threat |
| critical | "critical" | Immediate danger |

---

*This guide will be updated as new features are implemented.*
