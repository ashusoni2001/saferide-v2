# SafeRide V2 - API Testing Guide

> **Last Updated:** February 27, 2026
> **Backend Version:** 2.5.0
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

### 1.1 Prerequisites

1. **Ollama running** (for Llama classifier): `ollama serve` in a separate terminal
2. **Conda environment**: `conda activate saferide`

### 1.2 Start the Backend Server

```bash
cd E:/ML_WORK/ML_WORK/SafeRide-V2/backend
conda activate saferide
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### 1.3 Access Swagger UI

Open your browser and navigate to:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### 1.4 Authentication Required

**All API endpoints require authentication.** You must obtain a JWT access token via Google Sign-In before making any API calls (except `/health` and `/`).

- **Rate limiting:** 60 requests/minute per IP (HTTP), 10 connections/minute per user (WebSocket)
- **Token expiry:** Access tokens expire in 1 hour, use refresh token to get a new one

---

## 2. Authentication

> **Updated Session 25 (Feb 27, 2026):** Authentication is now **real Google Sign-In + JWT**. There is no dev mode bypass — all endpoints require a valid JWT access token.

### 2.1 Authentication Flow

```
1. User signs in with Google on mobile app → gets Google ID token
2. POST /auth/google with ID token → gets access_token + refresh_token
3. Use access_token as Bearer token for all API calls
4. When access_token expires (1hr), POST /auth/refresh with refresh_token
```

### 2.2 Auth Endpoints

#### POST /auth/google — Exchange Google ID Token for JWT

```bash
curl -X POST http://localhost:8000/auth/google \
  -H "Content-Type: application/json" \
  -d '{"id_token": "<GOOGLE_ID_TOKEN>"}'
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": "uuid",
    "name": "User Name",
    "email": "user@gmail.com",
    "is_enrolled": false
  }
}
```

**Error (401):** `{"detail": "Invalid Google token"}`

#### POST /auth/refresh — Refresh Access Token

```bash
curl -X POST http://localhost:8000/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "<REFRESH_TOKEN>"}'
```

**Response (200):** Same as `/auth/google` — returns new access + refresh tokens (rotation).

**Note:** Old refresh token is revoked after use (one-time use tokens).

#### GET /auth/me — Get Current User

```bash
curl http://localhost:8000/auth/me \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

**Response (200):**
```json
{
  "id": "uuid",
  "name": "User Name",
  "email": "user@gmail.com",
  "is_enrolled": false
}
```

#### POST /auth/logout — Revoke All Tokens

```bash
curl -X POST http://localhost:8000/auth/logout \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

**Response:** 204 No Content. All refresh tokens for this user are revoked.

### 2.3 Using Bearer Token

For all subsequent API calls, include the access token:

```
Authorization: Bearer <ACCESS_TOKEN>
```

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
    "whisper": "large-v3-turbo",
    "speaker": "ecapa_tdnn",
    "classifier": "llama"
  },
  "pipeline": {
    "max_queue_size": 100,
    "timeout_ms": 5000,
    "noise_reduction": false,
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
  "user_id": "uuid-string",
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
  "user_id": "uuid-string",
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
curl http://localhost:8000/api/v1/users/me/emergency-contacts \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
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
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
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
curl -X DELETE http://localhost:8000/api/v1/users/me/emergency-contacts \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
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

### 8.1 Audio Streaming

**WebSocket** `ws://localhost:8000/ws/audio/{ride_id}?token={jwt_access_token}`

Stream audio for real-time processing. Requires JWT access token as query parameter.

**Security:**
- **JWT required:** pass access token as `?token=` query param (obtained from `/auth/google`)
- **Ride ownership validated:** only the ride owner can connect
- **Rate limited:** max 10 WS connections per minute per user
- Empty or whitespace tokens are rejected

**Testing with wscat:**
```bash
# Install wscat
npm install -g wscat

# Connect to WebSocket (requires valid JWT access token)
wscat -c "ws://localhost:8000/ws/audio/<RIDE_ID>?token=<ACCESS_TOKEN>"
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

### 8.2 Events Stream

**WebSocket** `ws://localhost:8000/ws/events/{ride_id}?token={jwt_access_token}`

Subscribe to ride events without sending audio. Same JWT auth and ownership requirements as audio endpoint.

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
| 401 Unauthorized | Missing/invalid/expired JWT token | Obtain token via `POST /auth/google`, refresh via `POST /auth/refresh` |
| 403 Forbidden | Accessing another user's resource | You can only access your own rides/speakers |
| 404 Not Found | Invalid ID | Check the ID exists |
| 409 Conflict | Active ride exists | End current ride first |
| 422 Unprocessable Entity | Validation error | Check request body matches schema |
| 429 Too Many Requests | Rate limit exceeded (60/min) | Wait and retry |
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

*Last updated: February 27, 2026 (Session 25 — Real Google Sign-In + JWT auth, rate limiting, all dev bypasses removed)*
