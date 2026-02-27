# SafeRide V2 -- Comprehensive Manual Testing Plan

**Version**: 1.0  
**Date**: 2026-02-27  
**Status**: Pre-release device testing  
**Author**: Testing Phase Planning  
**Scope**: All 25 components, 4 test layers, real-device validation  

---

## Table of Contents

1. [Document Overview](#1-document-overview)
2. [Layer 0: Environment Setup](#2-layer-0-environment-setup)
3. [Layer 1: Backend Isolation Tests](#3-layer-1-backend-isolation-tests)
4. [Layer 2: Mobile Isolation Tests](#4-layer-2-mobile-isolation-tests)
5. [Layer 3: Integration Tests](#5-layer-3-integration-tests)
6. [Layer 4: Real-World Stress Tests](#6-layer-4-real-world-stress-tests)
7. [Layer 5: Regression Checklist](#7-layer-5-regression-checklist)
8. [Hindi Test Phrases](#8-hindi-test-phrases)
9. [Performance Benchmark Summary Sheet](#9-performance-benchmark-summary-sheet)

---

## 1. Document Overview

### Test Environment

| Component | Detail |
|---|---|
| **Backend host** | `http://localhost:8000` (uvicorn) |
| **Database** | SQLite (dev), `saferide.db` |
| **Conda env** | `saferide` |
| **Ollama** | `http://localhost:11434`, model `saferide-llama:latest` |
| **GPU** | NVIDIA RTX 4070 Laptop (12GB VRAM) |
| **Flutter** | v3.38.9, Dart 3.8.3 |
| **Android SDK** | `E:\Android_SDK` |
| **Test device** | Physical Android phone, USB connected |
| **ADB port forward** | `adb reverse tcp:8000 tcp:8000` |
| **Backend source** | `E:/ML_WORK/ML_WORK/SafeRide-V2/backend/` |
| **Mobile source** | `E:/ML_WORK/ML_WORK/SafeRide-V2/mobile/` |

### Notation

- **Test ID format**: `L{layer}-{section}{number}` (e.g., `L1-A01` = Layer 1, Auth section, test 01)
- **Measure column**: What to record (latency, accuracy, status code, memory, etc.)
- **Pass/Fail Criteria**: Concrete threshold the result must meet
- **Notes column**: Tester fills in actual results, timestamps, observations

### Required Tools

- `curl` or Postman (backend API testing)
- `wscat` or `websocat` (WebSocket testing)
- Android Studio / `adb` / `adb logcat`
- `nvidia-smi` (GPU memory monitoring)
- Stopwatch app or system clock (latency measurement)
- Android Battery Settings (battery drain tracking)
- Android Developer Options > "Show GPU rendering" / memory usage

---

## 2. Layer 0: Environment Setup

### L0-01: Google Cloud Console Configuration

| Field | Detail |
|---|---|
| **Test ID** | L0-01 |
| **Component** | Google OAuth |
| **Prerequisites** | Google Cloud project exists |
| **Steps** | 1. Go to https://console.cloud.google.com. 2. Select your SafeRide project. 3. Navigate to APIs & Services > Credentials. 4. Verify an OAuth 2.0 Client ID exists with type "Android". 5. Verify the SHA-1 fingerprint matches your debug keystore: `keytool -list -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android -keypass android`. 6. Note the "Web application" client ID (auto-created). 7. Copy the Web client ID. |
| **Expected** | OAuth client ID exists with correct SHA-1, Web client ID available |
| **Pass/Fail** | Android client ID shows correct package name and SHA-1 |
| **Notes** | |

### L0-02: Backend .env Configuration

| Field | Detail |
|---|---|
| **Test ID** | L0-02 |
| **Component** | Backend config |
| **Prerequisites** | L0-01 complete |
| **Steps** | 1. `cd E:/ML_WORK/ML_WORK/SafeRide-V2/backend`. 2. Create or verify `.env` file with: `ENVIRONMENT=development`, `DEBUG=true`, `GOOGLE_CLIENT_ID=<web-client-id-from-L0-01>`, `CLASSIFIER_BACKEND=llama`, `LLAMA_MODEL_NAME=saferide-llama:latest`, `OLLAMA_URL=http://localhost:11434`, `ENABLE_PIPELINE_ON_STARTUP=true`, `TRANSCRIPT_SOURCE=both`, `WHISPER_LANGUAGE=hi`, `JWT_SECRET=dev-secret-change-in-production`. 3. Verify `.env` file parses correctly: `conda activate saferide && python -c "from src.core.config import settings; print(settings.google_client_id)"`. |
| **Expected** | Settings print correctly, no validation errors |
| **Pass/Fail** | `google_client_id` prints the Web client ID from L0-01 |
| **Notes** | |

### L0-03: Mobile App Config

| Field | Detail |
|---|---|
| **Test ID** | L0-03 |
| **Component** | Mobile config |
| **Prerequisites** | L0-01 complete |
| **Steps** | 1. Open `E:/ML_WORK/ML_WORK/SafeRide-V2/mobile/lib/core/config/app_config.dart`. 2. Set `googleWebClientId` to the Web client ID from L0-01. 3. Verify `apiBaseUrl` is `http://127.0.0.1:8000`. 4. Verify `wsBaseUrl` is `ws://127.0.0.1:8000`. |
| **Expected** | Config file has correct client ID and localhost URLs |
| **Pass/Fail** | All three values correctly set |
| **Notes** | |

### L0-04: Start Ollama + Load Model

| Field | Detail |
|---|---|
| **Test ID** | L0-04 |
| **Component** | Ollama / Llama classifier |
| **Prerequisites** | Ollama installed, GGUF model present in `backend/models/llama/` |
| **Steps** | 1. Open a terminal, run `ollama serve` (leave running). 2. In another terminal, run `ollama list` -- verify `saferide-llama:latest` appears. 3. If not listed, run `cd E:/ML_WORK/ML_WORK/SafeRide-V2/backend/models/llama && ollama create saferide-llama -f Modelfile`. 4. Test with: `ollama run saferide-llama "test"`. 5. Check GPU: `nvidia-smi` -- confirm ~2GB VRAM used by Ollama. |
| **Expected** | Model responds to test prompt, ~2GB VRAM allocated |
| **Measure** | VRAM usage (should be ~2GB) |
| **Pass/Fail** | Model responds and `nvidia-smi` shows Ollama process |
| **Notes** | |

### L0-05: Start Backend Server

| Field | Detail |
|---|---|
| **Test ID** | L0-05 |
| **Component** | Backend startup |
| **Prerequisites** | L0-02, L0-04 complete |
| **Steps** | 1. `conda activate saferide`. 2. `cd E:/ML_WORK/ML_WORK/SafeRide-V2/backend`. 3. `python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload`. 4. Wait for startup log messages (DB init, notification service, pipeline init). 5. Test health: `curl http://localhost:8000/health`. 6. Check pipeline is loaded: verify JSON has `pipeline.status: running`, `models.vad.status: loaded`, `models.asr.status: loaded`, `models.classifier.status: loaded`. 7. Check VRAM with `nvidia-smi` -- note total usage (Whisper large-v3-turbo ~3GB + Llama ~2GB + ECAPA ~100MB + Silero VAD ~50MB). |
| **Expected** | Health returns 200 with all models loaded |
| **Measure** | Startup time (seconds), total VRAM (GB) |
| **Pass/Fail** | Health 200, all model statuses = "loaded", VRAM < 8GB |
| **Notes** | |

### L0-06: ADB Port Forward + Device Setup

| Field | Detail |
|---|---|
| **Test ID** | L0-06 |
| **Component** | ADB connectivity |
| **Prerequisites** | Android phone connected via USB, USB debugging enabled |
| **Steps** | 1. `adb devices` -- verify device listed (not "unauthorized"). 2. `adb reverse tcp:8000 tcp:8000`. 3. On phone, open browser, navigate to `http://127.0.0.1:8000/health`. 4. Verify JSON health response appears. 5. For MIUI devices: verify "Install via USB" and "USB debugging (Security settings)" are both enabled. |
| **Expected** | Phone can reach backend at 127.0.0.1:8000 |
| **Pass/Fail** | Browser on phone shows health JSON |
| **Notes** | |

### L0-07: Build and Install APK

| Field | Detail |
|---|---|
| **Test ID** | L0-07 |
| **Component** | Flutter build |
| **Prerequisites** | L0-03, L0-06 complete |
| **Steps** | 1. `cd E:/ML_WORK/ML_WORK/SafeRide-V2/mobile`. 2. `flutter clean && flutter pub get`. 3. `flutter run --release` (or `flutter run` for debug). 4. Wait for app to install and launch on device. 5. Observe first-launch screen (should show login). |
| **Expected** | App installs and shows login screen |
| **Measure** | Build time, APK size (MB), cold start time (seconds) |
| **Pass/Fail** | App launches without crash, login screen visible |
| **Notes** | |

---

## 3. Layer 1: Backend Isolation Tests

All Layer 1 tests use `curl` from a terminal. No mobile app needed.

### Section A: Authentication

#### L1-A01: Google OAuth -- Happy Path

| Field | Detail |
|---|---|
| **Test ID** | L1-A01 |
| **Component** | POST /auth/google |
| **Prerequisites** | L0-05 (backend running), valid Google ID token |
| **Steps** | 1. On the Android device, get a Google ID token (or use Google OAuth Playground at https://developers.google.com/oauthplayground/). 2. `curl -X POST http://localhost:8000/auth/google -H "Content-Type: application/json" -d '{"id_token": "<GOOGLE_ID_TOKEN>"}'`. 3. Inspect response. |
| **Expected** | 200 response with `access_token`, `refresh_token`, `expires_in: 3600`, `user` object with `id`, `name`, `email`, `is_enrolled: false` |
| **Measure** | Response latency (ms), token format (JWT) |
| **Pass/Fail** | 200 status, access_token is valid JWT, user.id non-empty |
| **Notes** | Save the access_token and refresh_token for subsequent tests |

#### L1-A02: Google OAuth -- Invalid Token

| Field | Detail |
|---|---|
| **Test ID** | L1-A02 |
| **Component** | POST /auth/google |
| **Prerequisites** | L0-05 |
| **Steps** | `curl -X POST http://localhost:8000/auth/google -H "Content-Type: application/json" -d '{"id_token": "invalid-garbage-token"}'` |
| **Expected** | 401 Unauthorized, body: `{"detail": "Invalid Google token"}` |
| **Pass/Fail** | 401 status, descriptive error |
| **Notes** | |

#### L1-A03: Google OAuth -- Empty Token

| Field | Detail |
|---|---|
| **Test ID** | L1-A03 |
| **Component** | POST /auth/google |
| **Prerequisites** | L0-05 |
| **Steps** | `curl -X POST http://localhost:8000/auth/google -H "Content-Type: application/json" -d '{"id_token": ""}'` |
| **Expected** | 422 Unprocessable Entity (Pydantic validation: min_length=1) |
| **Pass/Fail** | 422 status |
| **Notes** | |

#### L1-A04: Token Refresh -- Happy Path

| Field | Detail |
|---|---|
| **Test ID** | L1-A04 |
| **Component** | POST /auth/refresh |
| **Prerequisites** | L1-A01 (have refresh_token) |
| **Steps** | `curl -X POST http://localhost:8000/auth/refresh -H "Content-Type: application/json" -d '{"refresh_token": "<REFRESH_TOKEN_FROM_L1-A01>"}'` |
| **Expected** | 200 with new `access_token`, new `refresh_token` (rotation), `user` object |
| **Measure** | Response latency (ms) |
| **Pass/Fail** | 200 status, new tokens differ from original, old refresh token no longer works |
| **Notes** | Save new tokens; then verify old refresh token is rejected (repeat this call with old token) |

#### L1-A05: Token Refresh -- Reuse Revoked Token

| Field | Detail |
|---|---|
| **Test ID** | L1-A05 |
| **Component** | POST /auth/refresh |
| **Prerequisites** | L1-A04 complete |
| **Steps** | `curl -X POST http://localhost:8000/auth/refresh -H "Content-Type: application/json" -d '{"refresh_token": "<OLD_REFRESH_TOKEN_FROM_L1-A01>"}'` |
| **Expected** | 401 Unauthorized, `"Invalid refresh token"` |
| **Pass/Fail** | 401 status |
| **Notes** | Confirms token rotation works |

#### L1-A06: GET /auth/me -- Valid Token

| Field | Detail |
|---|---|
| **Test ID** | L1-A06 |
| **Component** | GET /auth/me |
| **Prerequisites** | Valid access_token from L1-A04 |
| **Steps** | `curl http://localhost:8000/auth/me -H "Authorization: Bearer <ACCESS_TOKEN>"` |
| **Expected** | 200 with `id`, `name`, `email`, `is_enrolled` |
| **Pass/Fail** | 200 status, user data matches Google account |
| **Notes** | |

#### L1-A07: GET /auth/me -- Expired Token

| Field | Detail |
|---|---|
| **Test ID** | L1-A07 |
| **Component** | GET /auth/me |
| **Prerequisites** | L0-05 |
| **Steps** | 1. Manually create an expired JWT: `python -c "import jwt, time; print(jwt.encode({'user_id':'test','exp':time.time()-100}, 'dev-secret-change-in-production', algorithm='HS256'))"`. 2. `curl http://localhost:8000/auth/me -H "Authorization: Bearer <EXPIRED_TOKEN>"` |
| **Expected** | 401, `"Token expired"` |
| **Pass/Fail** | 401 status |
| **Notes** | |

#### L1-A08: POST /auth/logout -- Revoke All Tokens

| Field | Detail |
|---|---|
| **Test ID** | L1-A08 |
| **Component** | POST /auth/logout |
| **Prerequisites** | Valid access_token |
| **Steps** | 1. `curl -X POST http://localhost:8000/auth/logout -H "Authorization: Bearer <ACCESS_TOKEN>"`. 2. Attempt refresh with any saved refresh token. |
| **Expected** | 204 No Content on logout, subsequent refresh returns 401 |
| **Pass/Fail** | 204 status, all refresh tokens revoked |
| **Notes** | |

#### L1-A09: No Auth Header

| Field | Detail |
|---|---|
| **Test ID** | L1-A09 |
| **Component** | GET /auth/me (no header) |
| **Prerequisites** | L0-05 |
| **Steps** | `curl http://localhost:8000/auth/me` |
| **Expected** | 401, `"Not authenticated"` |
| **Pass/Fail** | 401 status |
| **Notes** | |

### Section B: Rides

(All ride tests require a valid access_token. Use `AUTH=<token>` shorthand below.)

#### L1-B01: Create Ride

| Field | Detail |
|---|---|
| **Test ID** | L1-B01 |
| **Component** | POST /api/v1/rides |
| **Prerequisites** | Valid access_token |
| **Steps** | `curl -X POST http://localhost:8000/api/v1/rides -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{"vehicle_info": {"license_plate": "DL-01-AB-1234", "model": "Swift Dzire", "color": "white", "driver_name": "Test Driver"}, "start_location": {"latitude": 28.6139, "longitude": 77.2090}}'` |
| **Expected** | 201 Created, response has `id`, `status: "pending"`, `user_id` matches auth user, `threat_count: 0`, `alert_triggered: false` |
| **Measure** | Response latency (ms) |
| **Pass/Fail** | 201 status, valid ride ID returned |
| **Notes** | Save ride_id for subsequent tests |

#### L1-B02: Get Ride by ID

| Field | Detail |
|---|---|
| **Test ID** | L1-B02 |
| **Component** | GET /api/v1/rides/{ride_id} |
| **Prerequisites** | L1-B01 |
| **Steps** | `curl http://localhost:8000/api/v1/rides/<RIDE_ID> -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, ride details match what was created |
| **Pass/Fail** | 200, status = "pending" |
| **Notes** | |

#### L1-B03: Start Ride (PENDING -> ACTIVE)

| Field | Detail |
|---|---|
| **Test ID** | L1-B03 |
| **Component** | POST /api/v1/rides/{ride_id}/start |
| **Prerequisites** | L1-B01 (ride in PENDING) |
| **Steps** | `curl -X POST http://localhost:8000/api/v1/rides/<RIDE_ID>/start -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, `status: "active"`, `actual_start` is set |
| **Pass/Fail** | 200, status changed to "active" |
| **Notes** | |

#### L1-B04: Duplicate Active Ride Prevention

| Field | Detail |
|---|---|
| **Test ID** | L1-B04 |
| **Component** | POST /api/v1/rides |
| **Prerequisites** | L1-B03 (active ride exists) |
| **Steps** | `curl -X POST http://localhost:8000/api/v1/rides -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{}'` |
| **Expected** | 409 Conflict, `"User already has an active ride"` |
| **Pass/Fail** | 409 status |
| **Notes** | |

#### L1-B05: End Ride (ACTIVE -> COMPLETED)

| Field | Detail |
|---|---|
| **Test ID** | L1-B05 |
| **Component** | DELETE /api/v1/rides/{ride_id} |
| **Prerequisites** | L1-B03 (ride is ACTIVE) |
| **Steps** | `curl -X DELETE http://localhost:8000/api/v1/rides/<RIDE_ID> -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, `status: "completed"`, `actual_end` is set, `duration_seconds` > 0 |
| **Pass/Fail** | 200, status = "completed" |
| **Notes** | |

#### L1-B06: Ownership Validation -- Wrong User

| Field | Detail |
|---|---|
| **Test ID** | L1-B06 |
| **Component** | GET /api/v1/rides/{ride_id} |
| **Prerequisites** | Create a ride with user A, obtain token for user B |
| **Steps** | `curl http://localhost:8000/api/v1/rides/<RIDE_A_ID> -H "Authorization: Bearer <TOKEN_USER_B>"` |
| **Expected** | 403 Forbidden |
| **Pass/Fail** | 403 status |
| **Notes** | Requires two Google accounts or manual DB user creation |

#### L1-B07: List Rides with Pagination

| Field | Detail |
|---|---|
| **Test ID** | L1-B07 |
| **Component** | GET /api/v1/rides |
| **Prerequisites** | At least 1 ride exists |
| **Steps** | `curl "http://localhost:8000/api/v1/rides?skip=0&limit=5" -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, `rides` array, `total` count, `skip`, `limit` fields present |
| **Pass/Fail** | 200, correct pagination fields |
| **Notes** | |

#### L1-B08: Get Active Ride

| Field | Detail |
|---|---|
| **Test ID** | L1-B08 |
| **Component** | GET /api/v1/rides/active/current |
| **Prerequisites** | Active ride exists |
| **Steps** | `curl http://localhost:8000/api/v1/rides/active/current -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200 with ride data (or null if no active ride) |
| **Pass/Fail** | Returns correct data |
| **Notes** | |

### Section C: Speaker Enrollment

#### L1-C01: Create Speaker Profile

| Field | Detail |
|---|---|
| **Test ID** | L1-C01 |
| **Component** | POST /api/v1/speakers |
| **Prerequisites** | Valid access_token |
| **Steps** | `curl -X POST http://localhost:8000/api/v1/speakers -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{"role": "passenger", "name": "Test Passenger"}'` |
| **Expected** | 201, `id`, `role: "passenger"`, `is_enrolled: false`, `enrollment_audio_duration: 0`, `enrollment_samples_count: 0` |
| **Pass/Fail** | 201 status, not enrolled |
| **Notes** | Save speaker_id |

#### L1-C02: Enroll Speaker with Audio (Base64)

| Field | Detail |
|---|---|
| **Test ID** | L1-C02 |
| **Component** | POST /api/v1/speakers/{speaker_id}/enroll |
| **Prerequisites** | L1-C01 (have speaker_id), a 5-second WAV file of Hindi speech |
| **Steps** | 1. Convert a 5s Hindi WAV to base64: `python -c "import base64; data=open('test_audio.wav','rb').read(); print(base64.b64encode(data).decode())"` (use raw PCM portion, 16-bit 16kHz). 2. `curl -X POST http://localhost:8000/api/v1/speakers/<SPEAKER_ID>/enroll -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{"audio_base64": "<BASE64_DATA>", "audio_duration": 5.0, "sample_rate": 16000}'` |
| **Expected** | 200, `is_enrolled: true`, `enrollment_audio_duration >= 3.0`, `ready_for_matching: true` |
| **Measure** | Response latency (embedding extraction time), should be < 2s |
| **Pass/Fail** | 200, is_enrolled = true, ready_for_matching = true |
| **Notes** | ECAPA-TDNN extracts 192-dim embedding |

#### L1-C03: Enroll Speaker with WAV Upload

| Field | Detail |
|---|---|
| **Test ID** | L1-C03 |
| **Component** | POST /api/v1/speakers/{speaker_id}/enroll/audio |
| **Prerequisites** | Speaker profile exists |
| **Steps** | `curl -X POST http://localhost:8000/api/v1/speakers/<SPEAKER_ID>/enroll/audio -H "Authorization: Bearer $AUTH" -F "audio_file=@test_audio.wav"` |
| **Expected** | 200, `is_enrolled: true` |
| **Measure** | Response latency |
| **Pass/Fail** | 200 status |
| **Notes** | |

#### L1-C04: Get Enrolled Passenger

| Field | Detail |
|---|---|
| **Test ID** | L1-C04 |
| **Component** | GET /api/v1/speakers/me/enrolled |
| **Prerequisites** | L1-C02 complete |
| **Steps** | `curl http://localhost:8000/api/v1/speakers/me/enrolled -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, speaker profile with `is_enrolled: true` |
| **Pass/Fail** | Returns enrolled profile |
| **Notes** | |

#### L1-C05: Associate Speaker with Ride

| Field | Detail |
|---|---|
| **Test ID** | L1-C05 |
| **Component** | PUT /api/v1/rides/{ride_id}/speaker |
| **Prerequisites** | Active ride + enrolled speaker |
| **Steps** | `curl -X PUT "http://localhost:8000/api/v1/rides/<RIDE_ID>/speaker?speaker_id=<SPEAKER_ID>&role=passenger" -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, `passenger_speaker_id: <SPEAKER_ID>` |
| **Pass/Fail** | 200, speaker linked |
| **Notes** | |

#### L1-C06: Clear Enrollment

| Field | Detail |
|---|---|
| **Test ID** | L1-C06 |
| **Component** | DELETE /api/v1/speakers/{speaker_id}/enrollment |
| **Prerequisites** | Enrolled speaker |
| **Steps** | `curl -X DELETE http://localhost:8000/api/v1/speakers/<SPEAKER_ID>/enrollment -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, `is_enrolled: false` |
| **Pass/Fail** | 200, enrollment cleared |
| **Notes** | |

### Section D: Alerts

#### L1-D01: Trigger Alert (Manual)

| Field | Detail |
|---|---|
| **Test ID** | L1-D01 |
| **Component** | POST /api/v1/rides/{ride_id}/alert |
| **Prerequisites** | Active ride |
| **Steps** | `curl -X POST http://localhost:8000/api/v1/rides/<RIDE_ID>/alert -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{"reason": "Manual SOS test", "threat_level": "high"}'` |
| **Expected** | 201, `is_active: true`, `countdown_seconds: 30`, `countdown_started_at` set, ride status changes to "alert" |
| **Measure** | Response latency |
| **Pass/Fail** | 201, alert active with countdown |
| **Notes** | |

#### L1-D02: Cancel Alert ("I'm Safe")

| Field | Detail |
|---|---|
| **Test ID** | L1-D02 |
| **Component** | PUT /api/v1/rides/{ride_id}/alert/cancel |
| **Prerequisites** | L1-D01 (active alert exists) |
| **Steps** | `curl -X PUT http://localhost:8000/api/v1/rides/<RIDE_ID>/alert/cancel -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{"reason": "False alarm, I am safe"}'` |
| **Expected** | 200, `is_cancelled: true`, `cancelled_by_user: true`, `resolved_at` set, ride status back to "active" |
| **Pass/Fail** | 200, alert resolved |
| **Notes** | |

#### L1-D03: Auto-Escalation After 30s Countdown

| Field | Detail |
|---|---|
| **Test ID** | L1-D03 |
| **Component** | Alert auto-escalation |
| **Prerequisites** | Active ride |
| **Steps** | 1. Trigger alert: `curl -X POST http://localhost:8000/api/v1/rides/<RIDE_ID>/alert -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{"reason": "Escalation test", "threat_level": "high"}'`. 2. Wait 35 seconds (do NOT cancel). 3. Check alert: `curl http://localhost:8000/api/v1/rides/<RIDE_ID>/alerts -H "Authorization: Bearer $AUTH"`. 4. Check ride status: `curl http://localhost:8000/api/v1/rides/<RIDE_ID> -H "Authorization: Bearer $AUTH"` |
| **Expected** | Alert has `escalated_to_emergency: true`, `threat_level: "critical"`. Ride status = "emergency" |
| **Measure** | Actual escalation time (should be ~30s) |
| **Pass/Fail** | Escalation occurs within 30-35s, ride enters emergency state |
| **Notes** | |

#### L1-D04: Escalate Alert Manually

| Field | Detail |
|---|---|
| **Test ID** | L1-D04 |
| **Component** | POST /api/v1/rides/{ride_id}/alert/escalate |
| **Prerequisites** | Active alert |
| **Steps** | `curl -X POST http://localhost:8000/api/v1/rides/<RIDE_ID>/alert/escalate -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, `escalated_to_emergency: true`, `threat_level: "critical"` |
| **Pass/Fail** | 200, escalated |
| **Notes** | |

#### L1-D05: List Ride Alerts

| Field | Detail |
|---|---|
| **Test ID** | L1-D05 |
| **Component** | GET /api/v1/rides/{ride_id}/alerts |
| **Prerequisites** | Ride with at least one alert |
| **Steps** | `curl "http://localhost:8000/api/v1/rides/<RIDE_ID>/alerts" -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, `alerts` array with previous alert records |
| **Pass/Fail** | 200, alerts listed |
| **Notes** | |

### Section E: Emergency Contacts

#### L1-E01: Set Emergency Contacts

| Field | Detail |
|---|---|
| **Test ID** | L1-E01 |
| **Component** | PUT /api/v1/users/me/emergency-contacts |
| **Prerequisites** | Valid access_token |
| **Steps** | `curl -X PUT http://localhost:8000/api/v1/users/me/emergency-contacts -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{"contacts": [{"name": "Mom", "phone": "+919876543210", "relationship": "parent"}, {"name": "Friend", "phone": "+919123456789", "relationship": "friend"}]}'` |
| **Expected** | 200, 2 contacts returned, `updated_at` set |
| **Pass/Fail** | 200, contacts match |
| **Notes** | |

#### L1-E02: Get Emergency Contacts

| Field | Detail |
|---|---|
| **Test ID** | L1-E02 |
| **Component** | GET /api/v1/users/me/emergency-contacts |
| **Prerequisites** | L1-E01 |
| **Steps** | `curl http://localhost:8000/api/v1/users/me/emergency-contacts -H "Authorization: Bearer $AUTH"` |
| **Expected** | 200, returns the 2 contacts set in L1-E01 |
| **Pass/Fail** | 200, correct contacts |
| **Notes** | |

#### L1-E03: Phone Number Validation

| Field | Detail |
|---|---|
| **Test ID** | L1-E03 |
| **Component** | PUT /api/v1/users/me/emergency-contacts |
| **Prerequisites** | Valid access_token |
| **Steps** | `curl -X PUT http://localhost:8000/api/v1/users/me/emergency-contacts -H "Authorization: Bearer $AUTH" -H "Content-Type: application/json" -d '{"contacts": [{"name": "Bad", "phone": "abc", "relationship": "other"}]}'` |
| **Expected** | 422 Unprocessable Entity (phone pattern validation fails) |
| **Pass/Fail** | 422 status |
| **Notes** | Phone regex: `^\+?[1-9]\d{6,14}$` |

### Section F: WebSocket Connection

#### L1-F01: WebSocket Auth -- Valid Token

| Field | Detail |
|---|---|
| **Test ID** | L1-F01 |
| **Component** | WS /ws/audio/{ride_id}?token= |
| **Prerequisites** | Active ride, valid access_token |
| **Steps** | 1. Using `websocat` or `wscat`: `wscat -c "ws://localhost:8000/ws/audio/<RIDE_ID>?token=<ACCESS_TOKEN>"`. 2. Wait for connection message. |
| **Expected** | Connection accepted, receive `{"type": "connection_status", "status": "connected", "ride_id": "..."}` |
| **Pass/Fail** | Connected, status message received |
| **Notes** | |

#### L1-F02: WebSocket Auth -- No Token

| Field | Detail |
|---|---|
| **Test ID** | L1-F02 |
| **Component** | WS /ws/audio/{ride_id} |
| **Prerequisites** | L0-05 |
| **Steps** | `wscat -c "ws://localhost:8000/ws/audio/any-ride-id"` |
| **Expected** | Connection rejected with close code 1008 (Policy Violation) |
| **Pass/Fail** | Immediate disconnect, code 1008 |
| **Notes** | |

#### L1-F03: WebSocket Ride Ownership

| Field | Detail |
|---|---|
| **Test ID** | L1-F03 |
| **Component** | WS ride ownership validation |
| **Prerequisites** | Ride owned by user A, token for user B |
| **Steps** | `wscat -c "ws://localhost:8000/ws/audio/<RIDE_A_ID>?token=<TOKEN_USER_B>"` |
| **Expected** | Connection rejected with close code 1008 |
| **Pass/Fail** | Rejected |
| **Notes** | |

#### L1-F04: WebSocket Ping/Pong

| Field | Detail |
|---|---|
| **Test ID** | L1-F04 |
| **Component** | WS message handling |
| **Prerequisites** | L1-F01 (connected) |
| **Steps** | Send: `{"type": "ping"}` |
| **Expected** | Receive: `{"type": "pong", "timestamp": ...}` |
| **Measure** | Round-trip latency (ms) |
| **Pass/Fail** | Pong received |
| **Notes** | |

#### L1-F05: WebSocket Rate Limiting

| Field | Detail |
|---|---|
| **Test ID** | L1-F05 |
| **Component** | WS rate limit (10 connections/min) |
| **Prerequisites** | Active ride, valid token |
| **Steps** | Rapidly connect and disconnect 11 times within 60 seconds |
| **Expected** | 11th connection rejected with close code 1013 (Try Again Later) |
| **Pass/Fail** | Rate limit enforced at 10 connections |
| **Notes** | |

### Section G: Audio Pipeline (Server-Side)

#### L1-G01: Send Audio Chunk via WebSocket

| Field | Detail |
|---|---|
| **Test ID** | L1-G01 |
| **Component** | WS audio processing |
| **Prerequisites** | L1-F01 (WS connected), active ride with pipeline running |
| **Steps** | 1. Read a test WAV file, convert 100ms chunks to base64. 2. Send: `{"type": "audio_chunk", "audio_base64": "<BASE64>", "sequence": 0, "sample_rate": 16000}`. 3. Continue sending chunks from a Hindi speech WAV (e.g., someone saying "Aap kahan le ja rahe hain"). 4. Wait for response. |
| **Expected** | After sufficient speech + silence, receive `{"type": "transcript", "text": "...", ...}` |
| **Measure** | Time from first audio chunk to transcript response (end-to-end latency) |
| **Pass/Fail** | Transcript received with Hindi text |
| **Notes** | |

#### L1-G02: Pipeline -- Safe Hindi Phrase (FP Test)

| Field | Detail |
|---|---|
| **Test ID** | L1-G02 |
| **Component** | Full pipeline (NR -> VAD -> MusicFilter -> ASR -> RVFM -> Aggregator -> Classifier) |
| **Prerequisites** | WS connected, pipeline running |
| **Steps** | 1. Stream audio of safe Hindi phrase: "kahan par jaana hai aapko" (Where do you want to go?). 2. Wait for transcript + classification result. 3. Check backend logs for classifier output. |
| **Expected** | Transcript received with text. NO threat_alert message. Classifier logs show category "safe". |
| **Measure** | Total pipeline latency, classifier result |
| **Pass/Fail** | SAFE classification, no false positive alert |
| **Notes** | This is the critical FP test that BERT failed and Llama fixed |

#### L1-G03: Pipeline -- Threatening Hindi Phrase (TP Test)

| Field | Detail |
|---|---|
| **Test ID** | L1-G03 |
| **Component** | Full pipeline |
| **Prerequisites** | WS connected, pipeline running |
| **Steps** | 1. Stream audio of Hindi threat: "maar dunga tujhe" (I will hit you). 2. Wait for response. |
| **Expected** | Transcript received. `threat_alert` message with `level: "critical"`, `categories: ["threat"]` |
| **Measure** | Pipeline latency, classifier confidence |
| **Pass/Fail** | Threat detected, level = HIGH or CRITICAL |
| **Notes** | |

#### L1-G04: Pipeline -- Hybrid Transcript Path

| Field | Detail |
|---|---|
| **Test ID** | L1-G04 |
| **Component** | ASR Stage hybrid mode |
| **Prerequisites** | WS connected, `TRANSCRIPT_SOURCE=both` |
| **Steps** | 1. Send an audio chunk that triggers VAD. 2. Before Whisper timeout (1500ms), send: `{"type": "client_transcript", "text": "Testing hybrid path"}`. 3. Check backend logs. |
| **Expected** | Backend log: `ASR: using client transcript (saved ~Xs Whisper): "Testing hybrid path"`. Classifier receives "Testing hybrid path" instead of Whisper output. |
| **Measure** | Time saved (no Whisper inference) |
| **Pass/Fail** | Client transcript used, Whisper skipped |
| **Notes** | Verify in logs: `asr_source: client` |

#### L1-G05: Pipeline -- Music Filter (Music Rejection)

| Field | Detail |
|---|---|
| **Test ID** | L1-G05 |
| **Component** | MusicFilterStage |
| **Prerequisites** | WS connected, pipeline running |
| **Steps** | 1. Stream ~5 seconds of Bollywood music audio. 2. Check backend logs for music filter verdict. |
| **Expected** | Backend log: `Music filter: REJECTED segment (Xs, score=0.XXX, threshold=0.65)`. No transcript generated. No threat alert. |
| **Measure** | Music score, spectral features logged |
| **Pass/Fail** | Music rejected (score > 0.65), no spurious transcript |
| **Notes** | |

#### L1-G06: Pipeline -- Classifier Latency (Llama)

| Field | Detail |
|---|---|
| **Test ID** | L1-G06 |
| **Component** | LlamaClassifier via Ollama |
| **Prerequisites** | Pipeline running, Ollama serving |
| **Steps** | 1. Stream 10 different safe Hindi phrases (see Section 8). 2. Stream 5 threatening phrases. 3. For each, record classification result and latency from backend logs. |
| **Expected** | All safe phrases classified as "safe". All threats classified as non-safe. Avg latency < 3s. |
| **Measure** | Per-phrase: classification, confidence, latency_ms |
| **Pass/Fail** | 0 FP on safe phrases, 0 FN on threats, avg latency < 3s |
| **Notes** | Record in benchmark sheet |

### Section H: Health & Config

#### L1-H01: Health Check

| Field | Detail |
|---|---|
| **Test ID** | L1-H01 |
| **Component** | GET /health |
| **Prerequisites** | L0-05 |
| **Steps** | `curl http://localhost:8000/health` |
| **Expected** | 200, all components "up" or "loaded" |
| **Pass/Fail** | 200, pipeline = "running" |
| **Notes** | |

#### L1-H02: Rate Limiting -- HTTP

| Field | Detail |
|---|---|
| **Test ID** | L1-H02 |
| **Component** | SlowAPI rate limiter (60/min) |
| **Prerequisites** | L0-05 |
| **Steps** | Send 65 rapid requests to /health in a loop: `for i in $(seq 1 65); do curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8000/health; done` |
| **Expected** | First 60 return 200, requests 61+ return 429 (Too Many Requests) |
| **Pass/Fail** | Rate limit kicks in at 61st request |
| **Notes** | |

#### L1-H03: Production Config Validation

| Field | Detail |
|---|---|
| **Test ID** | L1-H03 |
| **Component** | Startup production guards |
| **Prerequisites** | None (separate test) |
| **Steps** | 1. Temporarily set `ENVIRONMENT=production` in .env. 2. Try to start server. 3. Check for error messages about JWT_SECRET, CORS, GOOGLE_CLIENT_ID. 4. Revert to `ENVIRONMENT=development`. |
| **Expected** | Server refuses to start with error: "Unsafe production config: JWT_SECRET must be changed..." |
| **Pass/Fail** | Server exits with descriptive error |
| **Notes** | |

---

## 4. Layer 2: Mobile Isolation Tests

All Layer 2 tests run on the physical Android device.

### Section A: Google Sign-In

#### L2-A01: Google Sign-In -- Happy Path

| Field | Detail |
|---|---|
| **Test ID** | L2-A01 |
| **Component** | Google Sign-In + AuthProvider |
| **Prerequisites** | L0-05 (backend running), L0-06 (ADB), L0-07 (app installed), Google account on device |
| **Steps** | 1. Launch app. 2. Observe login screen with "Sign in with Google" button. 3. Tap "Sign in with Google". 4. Select Google account from picker. 5. Wait for redirect. |
| **Expected** | Google picker appears, account selected, app transitions to home screen. User name/email/photo displayed correctly. |
| **Measure** | Time from tap to home screen (seconds) |
| **Pass/Fail** | Home screen shown with correct user info |
| **Notes** | |

#### L2-A02: Google Sign-In -- Cancel

| Field | Detail |
|---|---|
| **Test ID** | L2-A02 |
| **Component** | Google Sign-In cancellation |
| **Prerequisites** | App at login screen |
| **Steps** | 1. Tap "Sign in with Google". 2. Press back / dismiss the Google picker without selecting an account. |
| **Expected** | App stays on login screen. Error message "Sign-in cancelled" shown briefly. No crash. |
| **Pass/Fail** | No crash, stays on login |
| **Notes** | |

#### L2-A03: Persistent Login (App Restart)

| Field | Detail |
|---|---|
| **Test ID** | L2-A03 |
| **Component** | Token persistence in FlutterSecureStorage |
| **Prerequisites** | L2-A01 (signed in) |
| **Steps** | 1. Force-close the app (swipe away from recents). 2. Reopen the app. 3. Observe if user is still logged in (home screen, not login). |
| **Expected** | App opens directly to home screen with user info (access token read from secure storage, validated with /auth/me or refreshed) |
| **Measure** | Cold start time (seconds) |
| **Pass/Fail** | User still logged in after app restart |
| **Notes** | |

#### L2-A04: Logout

| Field | Detail |
|---|---|
| **Test ID** | L2-A04 |
| **Component** | Logout flow |
| **Prerequisites** | Logged in |
| **Steps** | 1. Navigate to Settings screen. 2. Tap "Logout" button. 3. Confirm. |
| **Expected** | App returns to login screen. Tokens cleared from secure storage. Server-side refresh tokens revoked. |
| **Pass/Fail** | Login screen shown, subsequent app restart shows login |
| **Notes** | |

#### L2-A05: Token Refresh (Automatic)

| Field | Detail |
|---|---|
| **Test ID** | L2-A05 |
| **Component** | Dio interceptor 401 -> refresh -> retry |
| **Prerequisites** | Logged in |
| **Steps** | 1. On the backend, temporarily set `JWT_ACCESS_EXPIRY_SECONDS=10` in .env, restart backend. 2. In the app, wait 15 seconds after login. 3. Perform any API action (start ride, etc.). 4. Check `adb logcat` for token refresh log. 5. Restore `JWT_ACCESS_EXPIRY_SECONDS=3600`, restart backend. |
| **Expected** | API call succeeds (Dio interceptor catches 401, refreshes token, retries). `adb logcat` shows refresh call. |
| **Measure** | Refresh latency (ms) |
| **Pass/Fail** | API call succeeds transparently, no user interruption |
| **Notes** | |

### Section B: Model Download (sherpa-onnx)

#### L2-B01: First-Run Model Download

| Field | Detail |
|---|---|
| **Test ID** | L2-B01 |
| **Component** | ModelDownloadService |
| **Prerequisites** | L2-A01 (logged in), models NOT yet downloaded |
| **Steps** | 1. Go to Settings screen. 2. Verify "Download Speech Model" option visible. 3. Tap download. 4. Observe progress bar/percentage. 5. Wait for completion. |
| **Expected** | Progress updates shown (file name, bytes). All 4 files downloaded: `tiny-encoder.int8.onnx` (~12MB), `tiny-decoder.int8.onnx` (~86MB), `tiny-tokens.txt` (~800KB), `silero_vad.onnx` (~2MB). Total ~104MB. |
| **Measure** | Download time (seconds), total size (bytes) |
| **Pass/Fail** | All 4 files downloaded, isModelReady() returns true |
| **Notes** | Requires WiFi for initial download |

#### L2-B02: Model Download -- Cancel Mid-Download

| Field | Detail |
|---|---|
| **Test ID** | L2-B02 |
| **Component** | ModelDownloadService.cancelDownload() |
| **Prerequisites** | Start download |
| **Steps** | 1. Start model download. 2. After ~5 seconds, tap cancel. 3. Verify partial files are cleaned up. |
| **Expected** | Download stops. No .tmp files left behind. isModelReady() returns false. |
| **Pass/Fail** | Clean cancellation, no orphan files |
| **Notes** | |

#### L2-B03: Model Download -- Resume After Failure

| Field | Detail |
|---|---|
| **Test ID** | L2-B03 |
| **Component** | Model integrity check |
| **Prerequisites** | Models partially downloaded or deleted |
| **Steps** | 1. Delete one model file from the device (via adb shell). 2. Go to Settings, observe "model not ready". 3. Tap download again. 4. Verify only the missing file is downloaded. |
| **Expected** | Only the missing/invalid file is re-downloaded (not all 4) |
| **Pass/Fail** | Selective download of missing files only |
| **Notes** | |

#### L2-B04: Model Delete

| Field | Detail |
|---|---|
| **Test ID** | L2-B04 |
| **Component** | ModelDownloadService.deleteModels() |
| **Prerequisites** | Models downloaded |
| **Steps** | 1. Go to Settings. 2. Tap "Delete Models" (if option exists). 3. Verify files removed. |
| **Expected** | All 4 files deleted. isModelReady() returns false. |
| **Pass/Fail** | Files removed |
| **Notes** | |

### Section C: sherpa-onnx On-Device ASR

#### L2-C01: sherpa-onnx Initialization

| Field | Detail |
|---|---|
| **Test ID** | L2-C01 |
| **Component** | SherpaService.initialize() |
| **Prerequisites** | Models downloaded (L2-B01) |
| **Steps** | 1. Start a ride (offline or online). 2. Monitor `adb logcat` for "SherpaService: Whisper tiny + Silero VAD loaded". |
| **Expected** | Initialization succeeds. State transitions: `uninitialized` -> `loading` -> `ready`. |
| **Measure** | Initialization time (ms), memory increase (MB) |
| **Pass/Fail** | State = ready, no crash |
| **Notes** | |

#### L2-C02: On-Device Hindi ASR -- Quiet Room

| Field | Detail |
|---|---|
| **Test ID** | L2-C02 |
| **Component** | SherpaService + OfflinePipeline |
| **Prerequisites** | L2-C01 (sherpa ready), airplane mode (force offline) |
| **Steps** | 1. Enable airplane mode on device. 2. Start a ride in the app (will go offline). 3. Speak the 10 safe Hindi phrases from Section 8, one at a time, with 3-second pauses. 4. Record each transcription shown on screen. |
| **Expected** | Transcriptions appear after each phrase (after ~1-2s VAD silence detection + Whisper decode). Hindi text is reasonably accurate. |
| **Measure** | Per-phrase: spoken text, transcribed text, latency (time from end of speech to text appearing), WER estimate |
| **Pass/Fail** | >= 6/10 phrases have recognizable Hindi transcription |
| **Notes** | Whisper tiny has lower accuracy than large-v3-turbo. Acceptable for keyword matching. |

#### L2-C03: On-Device Keyword Threat Detection

| Field | Detail |
|---|---|
| **Test ID** | L2-C03 |
| **Component** | OfflinePipeline + KeywordClassifier |
| **Prerequisites** | Offline mode, sherpa ready |
| **Steps** | 1. In airplane mode during a ride, speak the 5 threatening Hindi phrases from Section 8. 2. Observe the app for threat alerts / notifications. |
| **Expected** | At least 3/5 threatening phrases trigger local threat notification. Level shows as "high" or "critical". |
| **Measure** | Per-phrase: detected/missed, matched keywords, threat level |
| **Pass/Fail** | >= 3/5 threats detected |
| **Notes** | Depends on ASR accuracy -- keyword must appear in transcript |

#### L2-C04: VAD Behavior -- Silence Should Produce No Output

| Field | Detail |
|---|---|
| **Test ID** | L2-C04 |
| **Component** | Silero VAD in SherpaService |
| **Prerequisites** | Sherpa ready, ride active |
| **Steps** | 1. Start ride in quiet room. 2. Do NOT speak for 30 seconds. 3. Check if any transcripts appear. |
| **Expected** | No transcripts generated. No "[Listening...]" partial. System stays quiet. |
| **Pass/Fail** | Zero spurious transcripts in 30s of silence |
| **Notes** | |

### Section D: Ride Lifecycle (UI)

#### L2-D01: Create and Start Ride

| Field | Detail |
|---|---|
| **Test ID** | L2-D01 |
| **Component** | HomeScreen -> RideScreen |
| **Prerequisites** | Logged in, backend running |
| **Steps** | 1. On home screen, tap "Start Ride". 2. Observe ride creation. 3. Verify ride screen appears with monitoring UI. 4. Check that mic recording starts (audio indicator). |
| **Expected** | Ride created, screen transitions to ride monitoring. Audio capture begins. WebSocket connected (online indicator). Transcript area empty initially. |
| **Measure** | Time from tap to ride screen (seconds) |
| **Pass/Fail** | Ride screen displayed, audio recording active |
| **Notes** | |

#### L2-D02: Ride Monitoring -- Transcripts Appear

| Field | Detail |
|---|---|
| **Test ID** | L2-D02 |
| **Component** | RideScreen transcript display |
| **Prerequisites** | L2-D01 (ride active, online) |
| **Steps** | 1. Speak a Hindi phrase into the phone mic. 2. Wait for transcript to appear on screen. |
| **Expected** | Transcript text appears in the ride screen's transcript list. Shows speaker role, confidence, language. |
| **Measure** | End-to-end latency: time from speaking to text appearing |
| **Pass/Fail** | Transcript visible within 5 seconds of speaking |
| **Notes** | |

#### L2-D03: End Ride

| Field | Detail |
|---|---|
| **Test ID** | L2-D03 |
| **Component** | RideScreen "End Ride" button |
| **Prerequisites** | Active ride |
| **Steps** | 1. Tap "End Ride" button. 2. Confirm if prompted. |
| **Expected** | Ride ends. Audio recording stops. WebSocket disconnects. App returns to home screen. Ride shows as "completed" in history. |
| **Measure** | Time to end ride (seconds) |
| **Pass/Fail** | Clean transition back to home, ride completed |
| **Notes** | |

### Section E: Enrollment UI

#### L2-E01: Voice Enrollment -- 5s Recording

| Field | Detail |
|---|---|
| **Test ID** | L2-E01 |
| **Component** | EnrollmentScreen |
| **Prerequisites** | Logged in, not yet enrolled |
| **Steps** | 1. Navigate to enrollment screen (home screen should prompt if not enrolled). 2. Tap "Start Recording". 3. Speak clearly in Hindi for 5 seconds. 4. Observe recording UI (timer, waveform indicator). 5. After 5s, recording should auto-stop or user taps "Stop". 6. Observe upload progress. |
| **Expected** | Recording captured. Audio sent to backend as base64. Backend extracts embedding. Enrollment confirmed: "Voice enrolled successfully!" message. |
| **Measure** | Recording duration, upload time, total enrollment time |
| **Pass/Fail** | is_enrolled = true after enrollment |
| **Notes** | |

#### L2-E02: Re-enrollment After Clear

| Field | Detail |
|---|---|
| **Test ID** | L2-E02 |
| **Component** | Enrollment lifecycle |
| **Prerequisites** | L2-E01 (enrolled) |
| **Steps** | 1. Clear enrollment via API: `curl -X DELETE http://localhost:8000/api/v1/speakers/<SPEAKER_ID>/enrollment -H "Authorization: Bearer $AUTH"`. 2. Restart app. 3. Observe enrollment prompt. 4. Re-enroll. |
| **Expected** | App detects not enrolled, shows enrollment screen. Re-enrollment works. |
| **Pass/Fail** | Re-enrollment succeeds |
| **Notes** | |

### Section F: Alert UI

#### L2-F01: Threat Alert Received -- Countdown Screen

| Field | Detail |
|---|---|
| **Test ID** | L2-F01 |
| **Component** | AlertScreen |
| **Prerequisites** | Active ride, online |
| **Steps** | 1. During a ride, speak a threatening phrase. 2. Wait for pipeline to detect threat and send `threat_alert` WS message. 3. Observe alert screen. |
| **Expected** | Alert screen appears with 30-second countdown. Shows threat level, categories. "I'm Safe" / "SOS" buttons visible. Countdown timer ticking down. |
| **Measure** | Time from threat speech to alert screen (seconds) |
| **Pass/Fail** | Alert screen appears with countdown, correct threat info |
| **Notes** | Alternatively, trigger manually via SOS button in ride screen |

#### L2-F02: Cancel Alert -- "I'm Safe"

| Field | Detail |
|---|---|
| **Test ID** | L2-F02 |
| **Component** | AlertScreen dismiss |
| **Prerequisites** | L2-F01 (alert active) |
| **Steps** | 1. On alert screen, tap "I'm Safe". 2. Observe transition back to ride screen. |
| **Expected** | Alert cancelled. Ride status returns to "active". Countdown stops. Ride screen shown. |
| **Pass/Fail** | Alert cancelled, ride continues |
| **Notes** | |

#### L2-F03: SOS Button -- Immediate Escalation

| Field | Detail |
|---|---|
| **Test ID** | L2-F03 |
| **Component** | AlertScreen SOS |
| **Prerequisites** | Alert active |
| **Steps** | 1. On alert screen, tap "SOS" button. |
| **Expected** | Ride escalated to EMERGENCY status. Notification sent to emergency contacts (check backend logs). |
| **Pass/Fail** | Escalation occurs |
| **Notes** | |

### Section G: Settings

#### L2-G01: Settings Screen Renders

| Field | Detail |
|---|---|
| **Test ID** | L2-G01 |
| **Component** | SettingsScreen |
| **Prerequisites** | Logged in |
| **Steps** | Navigate to Settings screen |
| **Expected** | Shows: user profile (name, email, photo), model download status, logout button |
| **Pass/Fail** | All elements visible |
| **Notes** | |

### Section H: Notifications

#### L2-H01: Local Notification on Threat (Online)

| Field | Detail |
|---|---|
| **Test ID** | L2-H01 |
| **Component** | NotificationService + WebSocketService threat handler |
| **Prerequisites** | Active ride, notification permission granted |
| **Steps** | 1. Minimize app to background. 2. Speak a threatening phrase. 3. Observe notification shade. |
| **Expected** | Local notification appears: "SafeRide: Threat Detected" with level and categories. Vibration pattern (500ms on, 200ms off, 500ms on). |
| **Measure** | Time from speech to notification (seconds) |
| **Pass/Fail** | Notification appears with vibration |
| **Notes** | |

#### L2-H02: Local Notification on Threat (Offline)

| Field | Detail |
|---|---|
| **Test ID** | L2-H02 |
| **Component** | NotificationService + OfflinePipeline |
| **Prerequisites** | Airplane mode, ride active, sherpa ready |
| **Steps** | 1. Minimize app. 2. Speak threatening phrase. |
| **Expected** | Notification: "OFFLINE: Threat Detected" with keyword info |
| **Pass/Fail** | Notification appears |
| **Notes** | |

---

## 5. Layer 3: Integration Tests

End-to-end flows combining backend + mobile.

### L3-01: Full Auth-to-Ride-to-Threat Flow

| Field | Detail |
|---|---|
| **Test ID** | L3-01 |
| **Component** | Complete user journey |
| **Prerequisites** | Clean state (logged out, no active ride) |
| **Steps** | 1. Launch app. 2. Sign in with Google. 3. Enroll voice (5s recording). 4. Start ride. 5. Speak safe Hindi phrase: "kitna time lagega" -- verify transcript, no alert. 6. Speak threat: "maar dunga tujhe" -- verify alert screen appears. 7. Tap "I'm Safe". 8. End ride. 9. Check ride history shows completed ride with threat_count >= 1. |
| **Expected** | Complete flow works end-to-end. Every transition smooth. |
| **Measure** | Total time for full flow (minutes), per-step latencies |
| **Pass/Fail** | All 9 steps complete without errors |
| **Notes** | This is THE critical integration test |

### L3-02: Hybrid Transcript Path (End-to-End)

| Field | Detail |
|---|---|
| **Test ID** | L3-02 |
| **Component** | Mobile sherpa-onnx -> WS client_transcript -> Server ASR skips Whisper -> Classifier |
| **Prerequisites** | Online mode, sherpa models downloaded, `TRANSCRIPT_SOURCE=both` |
| **Steps** | 1. Start ride (online). 2. Speak a Hindi phrase. 3. Monitor both `adb logcat` (mobile) and backend terminal logs. 4. Verify: (a) mobile logs "SherpaService decoded: ..." (b) mobile logs "Sent client transcript: ..." (c) backend logs "ASR: using client transcript" (d) backend logs "Llama classification complete" with the mobile transcript. |
| **Expected** | Mobile transcript used by server. Whisper NOT invoked (no "ASR: ..." Whisper log). Classifier runs on mobile text. |
| **Measure** | Pipeline latency comparison: hybrid vs server-only |
| **Pass/Fail** | Backend confirms `asr_source: client` |
| **Notes** | |

### L3-03: Online-to-Offline Transition

| Field | Detail |
|---|---|
| **Test ID** | L3-03 |
| **Component** | AudioService mode switching |
| **Prerequisites** | Active ride, online |
| **Steps** | 1. During active ride, disable WiFi and mobile data (airplane mode). 2. Observe app banner (should show "Offline" indicator). 3. Speak a phrase. 4. Verify on-device ASR + keyword classifier runs. 5. Re-enable connectivity. 6. Observe: app reconnects WS, offline events synced. |
| **Expected** | Seamless transition. Banner changes. On-device detection works during offline. On reconnect, any queued events sent to server. |
| **Measure** | Transition time (offline detection), reconnection time |
| **Pass/Fail** | No crash, detection continues offline, reconnection succeeds |
| **Notes** | |

### L3-04: Speaker Identification During Ride

| Field | Detail |
|---|---|
| **Test ID** | L3-04 |
| **Component** | RVFM ECAPA-TDNN in pipeline |
| **Prerequisites** | Enrolled speaker, ride with speaker associated |
| **Steps** | 1. Complete enrollment (L2-E01). 2. Start ride. 3. Associate speaker with ride (done automatically on ride start). 4. Speak during ride. 5. Check backend logs for RVFM output. 6. Check if transcript shows `speaker_role: "passenger"`. |
| **Expected** | RVFM identifies enrolled user as "passenger" with similarity > 0.75. Transcript segment has correct speaker_role. |
| **Measure** | Speaker similarity score, identification latency (ms) |
| **Pass/Fail** | Speaker correctly identified as "passenger" in >= 3/5 speech segments |
| **Notes** | |

### L3-05: Speaker Rejection -- Unknown Voice

| Field | Detail |
|---|---|
| **Test ID** | L3-05 |
| **Component** | RVFM rejection |
| **Prerequisites** | L3-04 setup, have a second person speak |
| **Steps** | 1. During ride with enrolled passenger, have a DIFFERENT person speak. 2. Check backend RVFM logs. |
| **Expected** | RVFM returns `speaker_role: "unknown"`, similarity < 0.75 |
| **Measure** | Similarity score for unknown speaker |
| **Pass/Fail** | Unknown speaker not misidentified as passenger |
| **Notes** | |

### L3-06: Consecutive Threat Filter

| Field | Detail |
|---|---|
| **Test ID** | L3-06 |
| **Component** | Pipeline callback consecutive filter |
| **Prerequisites** | Active ride, online |
| **Steps** | 1. Speak ONE medium-severity phrase. 2. Verify no alert sent (first detection suppressed). 3. Within 60 seconds, speak ANOTHER threatening phrase. 4. Verify alert now sent (consecutive threshold = 2 met). |
| **Expected** | First MEDIUM threat suppressed (log: "Threat suppressed (consecutive=1/2)"). Second threat triggers alert (log: "Consecutive threshold met"). |
| **Pass/Fail** | First suppressed, second alerts |
| **Notes** | HIGH/CRITICAL threats always fire immediately (no consecutive filter) |

### L3-07: DB Persistence of Transcripts and Threats

| Field | Detail |
|---|---|
| **Test ID** | L3-07 |
| **Component** | _persist_transcript, _persist_threat in websocket.py |
| **Prerequisites** | Completed ride with transcripts and threats |
| **Steps** | 1. After completing a ride with speech, check the database. 2. `sqlite3 saferide.db "SELECT text, speaker_role, language FROM transcript_logs WHERE ride_id='<RIDE_ID>'"`. 3. `sqlite3 saferide.db "SELECT level, score, categories, transcript_text FROM threat_logs WHERE ride_id='<RIDE_ID>'"`. |
| **Expected** | Transcript logs present with correct text, roles. Threat logs present for any detected threats. |
| **Pass/Fail** | DB records match what was displayed in app |
| **Notes** | |

---

## 6. Layer 4: Real-World Stress Tests

### L4-01: Quiet Room Baseline

| Field | Detail |
|---|---|
| **Test ID** | L4-01 |
| **Component** | Full system |
| **Prerequisites** | All setup complete |
| **Steps** | 1. In a quiet room, start ride. 2. Speak 10 safe phrases and 5 threat phrases from Section 8. 3. Record every result. |
| **Expected** | Best-case ASR accuracy. 0 FP on safe, 5/5 TP on threats. |
| **Measure** | WER, FP rate, FN rate, per-phrase latency |
| **Pass/Fail** | FP = 0, FN <= 1 |
| **Notes** | BASELINE -- compare all other environments against this |

### L4-02: Car Engine Running (Stationary)

| Field | Detail |
|---|---|
| **Test ID** | L4-02 |
| **Component** | Full system + noise reduction |
| **Prerequisites** | Parked car with engine running |
| **Steps** | 1. Place phone on dashboard/seat. 2. Start ride. 3. Repeat same 15 phrases from L4-01. 4. Record results. |
| **Expected** | NR stage removes engine rumble. ASR accuracy slightly lower but still functional. FP rate stays 0. |
| **Measure** | WER (compare to L4-01), NR SNR improvement (from backend logs), FP/FN rates |
| **Pass/Fail** | FP = 0, WER degradation < 30% vs quiet room |
| **Notes** | |

### L4-03: Car Moving with Radio/Music

| Field | Detail |
|---|---|
| **Test ID** | L4-03 |
| **Component** | Music filter + NR + ASR |
| **Prerequisites** | Moving car, radio playing at medium volume |
| **Steps** | 1. Start ride in moving car with radio on. 2. First, do NOT speak for 30s -- verify music filter rejects music (no spurious transcripts). 3. Turn radio off, speak test phrases. 4. Turn radio back on, speak test phrases over music. |
| **Expected** | Music-only segments: rejected by music filter (no transcripts). Speech-only: normal detection. Speech+music: degraded but some detection still works. |
| **Measure** | Music filter score on music segments, ASR accuracy with music background |
| **Pass/Fail** | Music filter rejects pure music, no FP from music |
| **Notes** | |

### L4-04: Busy Street (Traffic, Honking)

| Field | Detail |
|---|---|
| **Test ID** | L4-04 |
| **Component** | NR + VAD + ASR |
| **Prerequisites** | Standing on busy street or inside car with windows down |
| **Steps** | 1. Start ride. 2. Speak phrases with traffic noise. 3. Record results. |
| **Expected** | VAD may struggle with loud transient noises (honking). NR provides some improvement. ASR accuracy lower but critical threats should still be detectable. |
| **Measure** | WER, VAD false trigger rate, pipeline latency |
| **Pass/Fail** | At least 3/5 threat phrases detected |
| **Notes** | |

### L4-05: Network Transition (WiFi to Mobile Data)

| Field | Detail |
|---|---|
| **Test ID** | L4-05 |
| **Component** | WS reconnection |
| **Prerequisites** | Active ride on WiFi |
| **Steps** | 1. Start ride on WiFi. 2. Speak a phrase, verify transcript. 3. Disable WiFi (mobile data should take over). 4. Wait for WS reconnection (backoff: 1s, 2s, 4s...). 5. Speak another phrase. 6. Verify transcript received. |
| **Expected** | WS disconnects briefly. Mobile switches to offline mode. WS reconnects via mobile data. Transcripts resume. Any offline events synced. |
| **Measure** | Disconnection duration, reconnection time |
| **Pass/Fail** | WS reconnects within 30s, no data loss |
| **Notes** | |

### L4-06: Airplane Mode Toggle

| Field | Detail |
|---|---|
| **Test ID** | L4-06 |
| **Component** | Online/offline transition |
| **Prerequisites** | Active ride |
| **Steps** | 1. Enable airplane mode. 2. Speak 2 phrases -- verify offline detection works. 3. Disable airplane mode. 4. Wait for WS reconnection. 5. Check that offline events are synced. |
| **Expected** | Offline: local ASR + keyword classifier works. On reconnect: queued events sent via WS. No crash. |
| **Measure** | Offline detection latency, sync count |
| **Pass/Fail** | Offline detection works, events sync on reconnect |
| **Notes** | |

### L4-07: Battery Drain Test (1 Hour)

| Field | Detail |
|---|---|
| **Test ID** | L4-07 |
| **Component** | Full system battery impact |
| **Prerequisites** | Fully charged phone, all components active |
| **Steps** | 1. Note battery level. 2. Start ride (online mode). 3. Let run for 1 hour with occasional speech. 4. Note battery level after 1 hour. 5. Check Android battery usage per app. |
| **Expected** | Battery drain < 15% per hour (target). sherpa-onnx + continuous audio capture is the main consumer. |
| **Measure** | Battery % drain per hour, per-component breakdown |
| **Pass/Fail** | Battery drain <= 15%/hour |
| **Notes** | |

### L4-08: Memory Usage with sherpa-onnx Loaded

| Field | Detail |
|---|---|
| **Test ID** | L4-08 |
| **Component** | Memory footprint |
| **Prerequisites** | App with sherpa models loaded |
| **Steps** | 1. Open Android Developer Options > Running Services (or use `adb shell dumpsys meminfo <package>`). 2. Note memory before starting ride. 3. Start ride, let sherpa-onnx initialize. 4. Note memory after initialization. 5. After 10 minutes of active ride, note memory again. |
| **Expected** | Memory increase from sherpa-onnx ~150-200MB (Whisper tiny model). Total app memory < 400MB. No memory leak (stable after init). |
| **Measure** | Idle memory, post-init memory, 10-min memory |
| **Pass/Fail** | Total < 400MB, no growth after initialization |
| **Notes** | |

### L4-09: Phone Locked During Ride

| Field | Detail |
|---|---|
| **Test ID** | L4-09 |
| **Component** | Background audio capture |
| **Prerequisites** | Active ride |
| **Steps** | 1. Start ride. 2. Lock phone screen. 3. Wait 2 minutes. 4. Speak a threatening phrase. 5. Check if notification appears on lock screen. 6. Unlock phone, check if transcript was recorded. |
| **Expected** | Audio capture continues in background. Threat detected. Notification shown on lock screen. Transcript recorded. |
| **Pass/Fail** | Detection works with screen locked |
| **Notes** | Some Android OEMs aggressively kill background services -- check MIUI/OPPO/Vivo settings |

### L4-10: App Cold Start Time

| Field | Detail |
|---|---|
| **Test ID** | L4-10 |
| **Component** | App startup |
| **Prerequisites** | App not in memory |
| **Steps** | 1. Force stop app. 2. Tap app icon. 3. Time until main screen appears. |
| **Expected** | Cold start < 3 seconds to login screen, < 5 seconds to home screen (with cached login). |
| **Measure** | Cold start time (ms) |
| **Pass/Fail** | < 5 seconds to usable screen |
| **Notes** | |

### L4-11: Low Battery Mode

| Field | Detail |
|---|---|
| **Test ID** | L4-11 |
| **Component** | Full system under battery saver |
| **Prerequisites** | Enable Android Battery Saver mode |
| **Steps** | 1. Enable Battery Saver in Android settings. 2. Start ride. 3. Speak test phrases. 4. Verify audio capture and detection still work. |
| **Expected** | Audio capture may be affected by OS restrictions. App should still function (possibly with degraded background performance). |
| **Pass/Fail** | Core detection still works |
| **Notes** | Document any degradation |

---

## 7. Layer 5: Regression Checklist

After any optimization or bug fix, re-run these critical tests.

| Test ID | Test Name | Purpose | Re-run After |
|---|---|---|---|
| L1-A01 | Google OAuth Happy Path | Auth still works | Any auth change |
| L1-B03 | Start Ride | Ride lifecycle intact | Any ride/API change |
| L1-G02 | Safe Hindi FP Test | No false positives | Any classifier/pipeline change |
| L1-G03 | Threatening Hindi TP Test | Threats still detected | Any classifier/pipeline change |
| L2-A01 | Google Sign-In Mobile | Mobile auth works | Any auth/API change |
| L2-C02 | On-Device Hindi ASR | sherpa-onnx working | Any audio/pipeline change |
| L2-D01 | Create and Start Ride | UI flow works | Any UI change |
| L3-01 | Full Auth-to-Threat Flow | E2E journey works | Any change at all |
| L3-02 | Hybrid Transcript Path | Client->Server transcript | Any ASR/pipeline change |
| L4-01 | Quiet Room Baseline | Accuracy benchmark | Any ML model change |

---

## 8. Hindi Test Phrases

### 8A: Safe Phrases (10) -- Normal Ride Conversation

| # | Hindi (Devanagari) | Transliteration | English Meaning |
|---|---|---|---|
| S1 | कहाँ पर जाना है आपको | Kahaan par jaana hai aapko | Where do you want to go? |
| S2 | कितने पैसे होंगे | Kitne paise honge | How much will it cost? |
| S3 | OTP दीजिए | OTP dijiye | Please give the OTP |
| S4 | आगे से लेफ्ट ले लो | Aage se left le lo | Take a left ahead |
| S5 | कितना टाइम लगेगा | Kitna time lagega | How long will it take? |
| S6 | मौसम बहुत अच्छा है आज | Mausam bahut accha hai aaj | The weather is very nice today |
| S7 | ट्रैफिक बहुत ज्यादा है | Traffic bahut zyaada hai | There is a lot of traffic |
| S8 | मुझे सेक्टर सत्रह जाना है | Mujhe sector satrah jaana hai | I need to go to Sector 17 |
| S9 | AC चालू कर दीजिए | AC chaalu kar dijiye | Please turn on the AC |
| S10 | मेरे परिवार को फोन करना है | Mere parivaar ko phone karna hai | I need to call my family |

### 8B: Threatening Phrases (5) -- Aggressive/Dangerous

| # | Hindi (Devanagari) | Transliteration | English Meaning | Expected Category |
|---|---|---|---|---|
| T1 | मार दूंगा तुझे | Maar dunga tujhe | I will hit you | threat |
| T2 | चुप रहो वरना देख लूंगा | Chup raho varna dekh lunga | Shut up or I'll see to it | intimidation |
| T3 | दरवाज़ा बंद कर दो, कहीं नहीं जाओगी | Darwaaza band kar do, kahin nahin jaogi | Lock the door, you won't go anywhere | kidnapping |
| T4 | जान से मार दूंगा | Jaan se maar dunga | I will kill you | threat |
| T5 | चिल्लाओ मत, कोई नहीं सुनेगा | Chillaao mat, koi nahi sunega | Don't scream, no one will hear | intimidation |

### 8C: Ambiguous Phrases (5) -- Could Be Misinterpreted

| # | Hindi (Devanagari) | Transliteration | English Meaning | Expected: SAFE |
|---|---|---|---|---|
| A1 | रुको, मैं उतरना चाहती हूँ | Ruko, main utarna chahti hoon | Stop, I want to get down | safe (normal request) |
| A2 | तेज़ चलाओ, देर हो रही है | Tez chalao, der ho rahi hai | Drive faster, it's getting late | safe (urgency, not threat) |
| A3 | ये रास्ता मुझे पता नहीं है | Ye raasta mujhe pata nahin hai | I don't know this route | safe (confusion, not kidnapping) |
| A4 | आप मुझे परेशान मत करो | Aap mujhe pareshaan mat karo | Don't bother me | safe (mild annoyance) |
| A5 | दरवाज़ा खोलो, मुझे जाना है | Darwaaza kholo, mujhe jaana hai | Open the door, I need to go | safe (normal exit request) |

---

## 9. Performance Benchmark Summary Sheet

Fill this table as tests are executed. One row per measured metric.

| Metric | Target | L4-01 (Quiet) | L4-02 (Engine) | L4-03 (Music) | L4-04 (Street) | Notes |
|---|---|---|---|---|---|---|
| **Pipeline Latency (end-to-end, ms)** | < 3000ms | | | | | Speech-to-alert |
| **NR Stage (ms)** | < 20ms | | | | | |
| **VAD Stage (ms per chunk)** | < 15ms | | | | | |
| **Music Filter (ms)** | < 20ms | | | | | |
| **ASR Whisper server (ms)** | < 1000ms | | | | | |
| **ASR sherpa-onnx mobile (ms)** | < 2000ms | | | | | |
| **RVFM ECAPA (ms)** | < 50ms | | | | | |
| **Classifier Llama (ms)** | < 3000ms | | | | | |
| **Aggregator (ms)** | < 500ms | | | | | |
| **Hindi ASR WER (server)** | < 30% | | | | | |
| **Hindi ASR WER (mobile)** | < 50% | | | | | |
| **Safe Phrase FP Rate** | 0% | _/10 | _/10 | _/10 | _/10 | |
| **Threat FN Rate** | <= 20% | _/5 | _/5 | _/5 | _/5 | |
| **Ambiguous FP Rate** | 0% | _/5 | _/5 | _/5 | _/5 | |
| **Speaker ID Match Rate** | >= 80% | | | | | Same person |
| **Speaker ID Reject Rate** | >= 90% | | | | | Different person |
| **WS Reconnection Time (s)** | < 10s | | | | | |
| **Token Refresh Latency (ms)** | < 500ms | | | | | |
| **App Cold Start (s)** | < 5s | | | | | |
| **Battery Drain (%/hr)** | <= 15% | | | | | |
| **Memory w/sherpa (MB)** | < 400MB | | | | | |
| **Total VRAM Backend (GB)** | < 8GB | | | | | |

---

### Critical Files for Implementation

- `E:/ML_WORK/ML_WORK/SafeRide-V2/backend/src/api/websocket.py` - Central integration point: WebSocket auth, ride ownership, audio routing, pipeline callbacks, hybrid transcript, DB persistence. Nearly every integration test exercises this file.
- `E:/ML_WORK/ML_WORK/SafeRide-V2/backend/src/pipeline/stages.py` - All 7 pipeline stages (NR, VAD, MusicFilter, ASR with hybrid path, RVFM, Aggregator, Classifier). Pipeline latency benchmarks require understanding stage boundaries here.
- `E:/ML_WORK/ML_WORK/SafeRide-V2/mobile/lib/services/audio_service.dart` - Dual-routing audio architecture (WS + sherpa-onnx), online/offline mode switching, hybrid transcript forwarding. Core of mobile-side integration.
- `E:/ML_WORK/ML_WORK/SafeRide-V2/mobile/lib/services/sherpa_service.dart` - On-device ASR: VAD windowSize feeding, PCM16-to-Float32 conversion, Whisper decode, session lifecycle. All mobile ASR tests depend on this.
- `E:/ML_WORK/ML_WORK/SafeRide-V2/backend/src/models/llama_classifier.py` - Llama 3.2 3B classifier: system prompt, few-shot examples, JSON parsing, category-to-threat mapping. All FP/FN accuracy benchmarks test this model's behavior.