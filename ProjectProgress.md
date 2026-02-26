# SafeRide V2 - Project Progress Tracker

> **Last Updated:** February 26, 2026 (Session 18 — Security Fixes)
> **Current Phase:** Phase 0 ✅ → Phase 1 ✅ → Phase 2 ✅ → Phase 3 ⚠️ → Phase 4 ✅ → Phase 5 ✅ → Phase 6 ✅ → Phase 7 🔄 → Phase 8 🔄 → Phase 9 ✅ → Phase 10 🔄
> **Status:** Features ~82% complete. Production readiness ~40-45%. Core pipeline works end-to-end. **175 tests (134 backend + 41 mobile)**. Session 18 fixed 6 security issues (3 CRITICAL, 3 HIGH). Remaining: real auth, deployment infra, offline device testing.
> **Feature Completion:** ~82% of MVP features built
> **Production Readiness:** ~40-45% — core security fixed; real auth, infra, ops still needed (est. 5-9 weeks)

---

## Quick Status Overview

| Phase | After S17 | After S18 | Key Gap |
|-------|-----------|-----------|---------|
| Phase 0: Project Setup | 100% | **100%** | — |
| Phase 1: Backend Core | 98% | **99%** | Redis configured but unused |
| Phase 2: ML Pipeline | 99% | **99%** | Classifier retrained F1=0.941. Safe-gate + music rejection + consecutive filter. |
| Phase 3: RVFM | 80% | **80%** | Still needs multi-ride speaker management |
| Phase 4: API/WebSocket | 97% | **99%** | Rate limiting ✅ (slowapi 60/min + WS 10/min). Ride ownership ✅. CORS ✅. |
| Phase 5: Mobile Foundation | 98% | **99%** | WS auth token ✅. Offline pipeline ✅. 22 Dart files. |
| Phase 6: Mobile UI | 75% | **75%** | 6 screens ✅. Missing: ride history detail |
| Phase 7: On-Device ML | 60% | **60%** | Keyword classifier + platform ASR + ONNX export. Deferred: on-device transformer. |
| Phase 8: Integration | 90% | **90%** | Offline fallback + mode switching + event sync. |
| Phase 9: Alert System | 85% | **85%** | Notification + auto-escalation + emergency contacts. |
| Phase 10: Testing | 75% | **80%** | **175 tests (134 backend + 41 mobile).** New: WS auth/ownership/rate-limit tests. |
| Phase 11: Optimization | 15% | **15%** | Safe-gate + music rejection + ONNX export + retrained model. |
| Phase 12: Deployment | 2% | **5%** | Production config validator ✅. .env.example ✅. |

---

## Current Session Status (Session 17 — Tier 5: On-Device ML + FP Reduction)

### Objective
Address the two biggest gaps: (1) 28% false positive rate on safe text from the classifier, and (2) zero offline capability. Also prepare ONNX export and kick off retraining with augmented data.

### Part A: Classifier FP Reduction (4 changes)

#### A1-A2: Safe-Confidence Gating + Threshold Tuning
- **Safe-gate**: If `safe_prob >= 0.75` AND no threat category exceeds `0.80`, suppress all threat categories. Directly fixes the core FP pattern (safe=0.90+ but verbal_abuse=0.41 slips through).
- **Threshold tuning**: verbal_abuse 0.40→0.50, sexual_harassment 0.40→0.45, intimidation 0.30→0.35
- Files: `backend/src/models/classifier.py`, `backend/models/threat_classifier/optimal_thresholds.json`

#### A3: Consecutive Detection Filter
- Per-ride threat tracking in `websocket.py`. HIGH/CRITICAL fire immediately. MEDIUM/LOW require 2+ detections within 60s before alerting client. All threats still persist to DB regardless.
- File: `backend/src/api/websocket.py`

#### A4: Music Rejection Heuristic
- For borderline VAD confidence (0.4-0.7): compute crest factor (peak/RMS) and zero-crossing rate. If crest_factor < 3.0 AND ZCR < 0.1, reject as music/non-speech.
- File: `backend/src/pipeline/stages.py`

**Expected FP reduction**: ~28% → ~12-15% (safe-gate + threshold tuning most impactful).

**Post-retrain threshold update**: verbal_abuse 0.50→0.60, safe 0.50→0.55, threat 0.35→0.45. Deployed to `optimal_thresholds.json` and `DEFAULT_THRESHOLDS`.

### Part B: On-Device Offline Foundation (6 components)

#### B1: Keyword Classifier (Dart)
- Pure Dart keyword-based threat classifier (`keyword_classifier.dart`). Ports keywords from `classifier.py`. Hindi (Devanagari), English, kidnapping, harassment keyword lists. Returns level/score/categories/matchedKeywords. Zero external dependencies.

#### B2: Offline Pipeline Service
- Orchestrates offline detection using `speech_to_text` (wraps Android SpeechRecognizer). Flow: start listening → on final result → run KeywordClassifier → emit via StreamController → show notification for HIGH+.
- Auto-restarts STT sessions (Android ~60s limit). Hindi locale (hi_IN) with fallback.
- File: `offline_pipeline.dart`. Dep: `speech_to_text: ^7.0.0`

#### B3: Offline Event Queue
- SharedPreferences-based persistence for transcripts/threats captured offline. `enqueue()`, `drainAll()`, `loadFromDisk()`. Synced when connectivity restores.
- File: `offline_queue.dart`

#### B4: Hybrid Audio Service
- `audio_service.dart` now tries WS first, falls back to offline pipeline if WS fails. Listens to `connectionStatus` for seamless mode switching. `_switchToOffline()` / `_switchToOnline()`.

#### B5-B6: Providers + RideNotifier Wiring
- Added `offlinePipelineProvider`, `offlineQueueProvider`, `keywordClassifierProvider` to `service_providers.dart`.
- `ride_provider.dart`: subscribes to offline pipeline results, adds transcripts (speaker='offline'), queues for server sync, triggers alert phase for HIGH/CRITICAL offline threats.

### Part C: ONNX Export Script
- `backend/training/export_onnx.py` — exports HingRoBERTa to ONNX with dynamic axes, opset 14, validation (max diff < 1e-4), optional INT8 quantization.
- Usage: `python -m training.export_onnx [--quantize]`

### Part D: Training Data Augmentation + Retrain ✅
- Added 100+ safe conversation templates (navigation, payment, small talk, phone calls, weather, Devanagari). Safe class: 1000→2500 samples.
- Added 30+ paraphrased threat variants to reduce template memorization.
- Total synthetic: 5000→6700 samples.
- **Retrain completed** (5-fold CV + final model):
  - **5-Fold CV**: F1-macro = 0.923 ± 0.002 (was 0.916 ± 0.002)
  - **Final model Val F1-macro**: 0.9408 (was 0.932)
  - **Final model Test F1-macro**: 0.9367
  - **Safe F1**: 0.847 (was 0.800) — +4.7% improvement
  - **Safe recall**: 0.892 (was ~0.82) — +7% improvement
  - **Raw FP rate on combined**: 26.2% (was 28%) — model alone gives ~2% reduction
  - **Per-fold**: 0.926, 0.924, 0.924, 0.920, 0.921
- **Optimized thresholds deployed**: safe=0.55, verbal_abuse=0.60, threat=0.45, sexual_harassment=0.30, intimidation=0.30, kidnapping=0.30
- **Model exported** to `backend/models/threat_classifier/` (1129.3 MB, 9 files)

### Part E: Tests
- **Backend**: 12 new FP reduction tests (`test_classifier_fp.py`). Total: 112 passing.
- **Mobile**: 17 keyword classifier tests + 13 offline queue tests. Total: 41 passing.
- **Grand total**: 153 tests (112 backend + 41 mobile).
- `flutter analyze`: 0 issues.

### New Files (5)
- `backend/training/export_onnx.py` — ONNX export script
- `backend/tests/test_classifier_fp.py` — 12 FP reduction tests
- `mobile/lib/services/keyword_classifier.dart` — offline keyword classifier
- `mobile/lib/services/offline_pipeline.dart` — platform ASR + classifier orchestrator
- `mobile/lib/services/offline_queue.dart` — offline event persistence
- `mobile/test/services/keyword_classifier_test.dart` — 17 tests
- `mobile/test/services/offline_queue_test.dart` — 13 tests

### Modified Files (7)
- `backend/src/models/classifier.py` — safe-gate + threshold constants
- `backend/src/pipeline/stages.py` — music rejection heuristic
- `backend/src/api/websocket.py` — consecutive detection filter
- `backend/models/threat_classifier/optimal_thresholds.json` — tuned thresholds
- `backend/training/synthetic_data.py` — 130+ new templates, paraphrased variants
- `mobile/pubspec.yaml` — added speech_to_text
- `mobile/lib/services/audio_service.dart` — hybrid online/offline
- `mobile/lib/providers/ride_provider.dart` — offline result handling
- `mobile/lib/providers/service_providers.dart` — offline providers

### Remaining for Future Sessions
- On-device ONNX Runtime Mobile (transformer inference on phone) — deferred
- Rate limiting
- Redis caching
- Docker deployment config
- Real-world FP testing with retrained model + safe-gate + consecutive filter stack

---

## Session 18: Security Fixes (Feb 26, 2026)

### 6 Issues Fixed

| # | Issue | Severity | Fix | Files |
|---|-------|----------|-----|-------|
| 1 | WebSocket ride_id ownership not validated | **CRITICAL** | `_validate_ride_ownership()` — DB check ride.user_id == authenticated user + connectable state check | `websocket.py` |
| 2 | CORS = `[]` in production blocks all API calls | **CRITICAL** | Configurable `cors_origins` field, `cors_origins_list` property | `config.py`, `main.py` |
| 3 | Mobile WS sends no auth token | **HIGH** | Pass `authProvider.userId` as `?token=` query param through ride_provider → audio_service → websocket_service | `ride_provider.dart`, `audio_service.dart`, `websocket_service.dart` |
| 4 | Auth dev bypass accepts empty tokens | **HIGH** | Reject empty/whitespace in both `get_current_user_id()` and `_authenticate_websocket()` | `deps.py`, `websocket.py` |
| 5 | No rate limiting anywhere | **HIGH** | slowapi 60 req/min per IP (HTTP) + WS 10 connections/min per user | `requirements.txt`, `main.py`, `websocket.py` |
| 6 | No production config validation | **MEDIUM** | Startup guard checks JWT secret + CORS; refuses to start if unsafe | `config.py`, `main.py` |

### Test Coverage
- **22 new tests added** (2 auth empty-token + 7 CORS/config/production-validator + 13 WS ownership/rate-limit/auth)
- **Total: 175 tests** (134 backend + 41 mobile), up from 153
- Backend line coverage: ~35% → ~45%
- `flutter analyze`: 0 issues

### Files Modified (8)
- `backend/src/core/config.py` — cors_origins field, cors_origins_list property, validate_production_settings()
- `backend/src/main.py` — CORS fix, startup guard, slowapi middleware
- `backend/src/api/deps.py` — reject empty/whitespace tokens
- `backend/src/api/websocket.py` — ride ownership validation, WS auth tightening, WS rate limit
- `backend/requirements.txt` — added slowapi>=0.1.9
- `mobile/lib/services/websocket_service.dart` — token param, URL building, reconnect preserves token
- `mobile/lib/services/audio_service.dart` — token forwarding
- `mobile/lib/providers/ride_provider.dart` — reads authProvider.userId, passes as token

### Files Created (1)
- `backend/tests/test_websocket_auth.py` — 13 tests for ride ownership, WS rate limit, WS auth

---

## Honest Audit (Feb 25, 2026 — Post Session 17)

### What Actually Works (Verified on Device)
- Full online pipeline: Audio → WS → VAD → ASR → RVFM → Classifier → WS → UI (Session 9 physical phone test)
- All 6 mobile screens: Complete UIs, no stubs, proper error handling
- Threat classifier: F1=0.941, 10-15ms inference, safe-gate + optimized thresholds
- WebSocket: Reconnect with exponential backoff, persistent stream controllers
- Notification system: Multi-backend (Console/Twilio/FCM), auto-escalation
- Database schema: Async SQLAlchemy, Alembic migrations, proper indexes
- 153 tests passing (112 backend + 41 mobile)

### What's Uncertain / Never Tested on Device
- **Offline mode**: Code complete, unit tested, but NEVER run end-to-end on real device
- **Online→Offline switching**: Logic exists but untested under real network conditions
- **Release APK/AAB**: Never built. Debug signing keys only.
- **Full alert→SOS→notification chain on device**: Individual pieces work, chain unverified
- **Platform ASR Hindi**: Requires user to download Hindi language pack

### Critical Issues Found

| Severity | Issue | Location | Status |
|----------|-------|----------|--------|
| **CRITICAL** | WebSocket ride_id ownership NOT validated | `websocket.py` | ✅ Fixed S18 |
| **CRITICAL** | CORS = `[]` in production — blocks ALL API calls | `main.py` | ✅ Fixed S18 |
| **CRITICAL** | `.env` with secrets possibly in git history | `.env` | ⚠️ Open |
| **HIGH** | Auth is dev stub — any string = valid user_id | `deps.py` | ⚠️ Tightened (empty rejected), real auth still needed |
| **HIGH** | WS token in URL query param (logged by proxies) | `websocket.py` | ⚠️ Open (use WSS in production) |
| **HIGH** | Whisper single-instance — max ~1.25 concurrent rides | `orchestrator.py` | ⚠️ Open |
| **HIGH** | No rate limiting anywhere | All endpoints | ✅ Fixed S18 |
| **MEDIUM** | docker-compose references missing init script | `scripts/init-db.sql` | ⚠️ Open |
| **MEDIUM** | Redis configured but completely unused | `config.py` | ⚠️ Open |
| **MEDIUM** | 42 bare `except Exception` — silent failures | Backend-wide | ⚠️ Open |
| **MEDIUM** | DB pool 5+10 — bottleneck at ~10 users | `config.py` | ⚠️ Open |

### Honest Numbers (Updated Feb 26, Post S18)

| Area | Pre-S18 | Post-S18 |
|------|---------|----------|
| Feature Completion | ~80% | **~82%** |
| Production Readiness | ~30-35% | **~40-45%** |
| Backend Tests | 112 (~35% coverage) | **134 (~45% coverage)** |
| Mobile Tests | 41 | **41** |
| Total Tests | 153 | **175** |
| Integration Tests | Zero | **Zero** |
| Critical/High Issues | 7 | **3 remaining** |

### Path to Production (Estimated 5-9 Weeks)

| Phase | Est. | What | Status |
|-------|------|------|--------|
| Security fixes (core) | ~~1-2w~~ | WS ride validation, CORS, rate limiting, empty token rejection | ✅ Done (S18) |
| Security fixes (remaining) | 1w | Real JWT/OAuth auth, secrets rotation, WSS | ⚠️ Pending |
| Infrastructure | 1-2w | Fix docker-compose, PostgreSQL init, env separation | ⚠️ Pending |
| Ops hardening | 1w | Monitoring, health checks, graceful shutdown | ⚠️ Pending |
| Scalability | 2-3w | Parallel Whisper, pooling, Redis | ⚠️ Pending |
| Testing | 2-3w | Integration, load, device, security tests | ⚠️ Pending |

---

## Previous Session (Session 16 — Tier 4: Alert System + Testing)

### Objective
Build the missing alert/notification pipeline (threats detected but nobody gets notified) and establish critical-path test coverage. This was the highest-priority gap: the system could detect threats but had zero external communication.

### Part A: Notification System (6 steps completed)

#### A1: Notification Backend Interface + Console Backend
- Created pluggable `NotificationBackend` ABC with `send_sms()`, `send_push()`, `is_available()`
- `NotificationResult` dataclass for tracking (success, channel, recipient, error, timestamp)
- `ConsoleNotificationBackend` — logs all notifications, always returns success (dev/testing)
- `NotificationService` orchestrator — fetches user contacts from DB, dispatches SMS/push, updates Alert tracking fields
- Added config: `notification_backend`, `notification_enabled`, `twilio_*`, `fcm_*` settings

#### A2: Real Notification Backends (Twilio + FCM)
- `TwilioSMSBackend` — uses Twilio Python SDK with `run_in_executor` for async, graceful degradation when unconfigured
- `FCMBackend` — uses `firebase-admin` SDK, initializes from credentials file, graceful degradation
- Dependencies added as commented lines in requirements.txt (opt-in: `twilio>=9.0.0`, `firebase-admin>=6.0.0`)

#### A3: Emergency Contact Management API
- `GET /api/v1/users/me/emergency-contacts` — list contacts
- `PUT /api/v1/users/me/emergency-contacts` — set/replace all (max 5)
- `DELETE /api/v1/users/me/emergency-contacts` — clear all
- Schemas: `EmergencyContact` (name, phone with E.164 pattern, relationship), request/response models
- Reads/writes `User.emergency_contacts` JSON field (no migration needed)

#### A4: Wire Notification Service into Alert Flow
- `trigger_alert()` — sends notifications for HIGH+ threat levels via `notify_emergency_contacts()`
- `escalate_alert()` — replaced TODO with actual `notify_escalation()` dispatch
- Pipeline callback — HIGH+ threats trigger notification via `_notify_on_pipeline_threat()` (dedup check)
- `get_notification_service()` dependency in `deps.py`
- Initialized in `main.py` lifespan (auto-selects backends based on config, always includes console)

#### A5: Backend Auto-Escalation
- `_start_escalation_countdown()` — creates `asyncio.create_task()` with sleep (default 30s)
- Auto-escalates: sets `threat_level=CRITICAL`, `ride.status=EMERGENCY`, sends escalation notifications
- `_cancel_escalation_countdown()` — cancels background task when user presses "I'm Safe"
- `_escalation_tasks: dict[str, asyncio.Task]` tracks active countdowns

#### A6: Mobile Local Notifications
- Created `NotificationService` Dart singleton wrapping `flutter_local_notifications`
- Android channel: `saferide_threat_alerts` (high importance, sound, vibration pattern [0,500,200,500])
- Initialized in `main.dart` at startup
- `websocket_service.dart` calls `_showThreatNotification()` on `threat_alert` WS messages (filters LOW/SAFE)
- Added `POST_NOTIFICATIONS` permission to AndroidManifest.xml

### Part B: Testing (8 steps completed)

#### B1: Test Infrastructure
- `backend/tests/conftest.py` — full fixture set:
  - `db_engine` (in-memory SQLite), `db_session` (async with rollback)
  - Service fixtures: `ride_service`, `speaker_service`, `notification_service`
  - Data fixtures: `test_user` (with emergency contacts), `test_user_2`, `test_ride` (ACTIVE), `test_pending_ride`, `test_alert`
  - `app` (FastAPI with dependency overrides for test DB, test user, console notification)
  - `client` (httpx `AsyncClient` with `ASGITransport`)

#### B2-B7: Backend Tests (100 tests)

| File | Tests | Coverage Area |
|------|-------|---------------|
| `test_core.py` | 36 | Settings, enums, types, exceptions |
| `test_services.py` | 18 | RideService (15: CRUD, state transitions, threat levels), SpeakerService (3) |
| `test_api_rides.py` | 11 | Create, get, list, start, end, active ride |
| `test_api_alerts.py` | 11 | Trigger, cancel, list, active, escalate |
| `test_api_speakers.py` | 8 | Create, list, get, delete |
| `test_auth.py` | 5 | Dev mode: no token, raw token, JWT, expired fallback, optional auth |
| `test_notification.py` | 11 | Console backend (3), Twilio unconfigured (3), NotificationService (5) |

#### B8: Mobile Widget Tests (11 tests)

| File | Tests | Coverage Area |
|------|-------|---------------|
| `widget_test.dart` | 1 | App renders login screen for unauthenticated user |
| `alert_screen_test.dart` | 4 | Renders UI, countdown decrements, "I'M SAFE" calls dismiss, "SOS NOW" calls triggerSOS |
| `ride_screen_test.dart` | 6 | Status chips, transcripts, empty state, connection banner, end ride dialog, SOS dialog |

### Test Results Summary

```
Backend:  100 passed, 4 warnings (JWT key length — cosmetic) in 6.87s
          36% line coverage (core/services/notification well covered; pipeline/models untested)
Mobile:   11 passed in ~2s
          flutter analyze: 0 issues
Total:    111 tests, all passing
```

### Files Created (14)

| File | Purpose |
|------|---------|
| `backend/src/services/notification/__init__.py` | Package exports |
| `backend/src/services/notification/base.py` | NotificationBackend ABC + NotificationResult |
| `backend/src/services/notification/console.py` | ConsoleNotificationBackend (dev/test) |
| `backend/src/services/notification/service.py` | NotificationService orchestrator |
| `backend/src/services/notification/twilio_backend.py` | TwilioSMSBackend |
| `backend/src/services/notification/fcm_backend.py` | FCMBackend |
| `backend/src/api/emergency_contacts.py` | Emergency contact CRUD endpoints |
| `backend/tests/conftest.py` | Test fixtures (DB, services, app, client) |
| `backend/tests/test_api_rides.py` | Rides API tests |
| `backend/tests/test_api_alerts.py` | Alerts API tests |
| `backend/tests/test_api_speakers.py` | Speakers API tests |
| `backend/tests/test_services.py` | Service unit tests |
| `backend/tests/test_auth.py` | Auth dependency tests |
| `backend/tests/test_notification.py` | Notification service tests |
| `mobile/lib/services/notification_service.dart` | Local notifications singleton |
| `mobile/test/screens/alert_screen_test.dart` | AlertScreen widget tests |
| `mobile/test/screens/ride_screen_test.dart` | RideScreen widget tests |

### Files Modified (11)

| File | Change |
|------|--------|
| `backend/src/core/config.py` | Added notification settings (backend, enabled, twilio_*, fcm_*) |
| `backend/src/api/schemas.py` | Added EmergencyContact, EmergencyContactsRequest/Response |
| `backend/src/api/__init__.py` | Export emergency_contacts_router |
| `backend/src/api/deps.py` | Added get_notification_service() dependency |
| `backend/src/api/alerts.py` | Wired notifications into trigger/escalate, added auto-escalation tasks |
| `backend/src/api/websocket.py` | Added _notify_on_pipeline_threat() for HIGH+ detections |
| `backend/src/main.py` | NotificationService initialization in lifespan, emergency contacts router |
| `backend/src/services/__init__.py` | Export notification classes |
| `backend/.env.example` | Notification settings section |
| `backend/requirements.txt` | twilio, firebase-admin (commented, opt-in) |
| `mobile/lib/main.dart` | Initialize NotificationService at startup |
| `mobile/lib/services/websocket_service.dart` | Show local notification on threat_alert |
| `mobile/android/app/src/main/AndroidManifest.xml` | POST_NOTIFICATIONS permission |

---

## Previous Session Status (Session 15 — STT Quality Overhaul)

### Objective
Fix garbage Hindi/Hinglish transcription quality on physical phone testing. Whisper was producing nonsensical output ("Biasa nga wapen", "Mareh mirabhigang oink pereh") for Hindi speech.

### Root Cause Analysis
1. **Language auto-detection fails on short Hindi clips (1-2s)** — Whisper guesses Turkish, Korean, Indonesian, Tamil instead of Hindi
2. **DeepFilterNet3 NR degrades audio** — 16kHz→48kHz→16kHz resampling adds artifacts
3. **Double VAD** — Silero VAD + Whisper internal vad_filter cut speech aggressively
4. **Segments too short** — 1-2s clips give Whisper insufficient context for Hindi

### Iteration 1: Tier A+B Fixes (Still Garbage)
- Upgraded Whisper: small → large-v3-turbo (809M params, ~2.5GB VRAM)
- Added DeepFilterNet3 noise reduction
- Added `voiceRecognition` Android audio source (hardware-optimized for ASR)
- Added hallucination filtering (regex patterns, per-segment confidence checks)
- Added float32 pipeline pass-through (eliminates int16 quantization loss)
- Added initial_prompt for Hinglish style conditioning
- **Result:** English transcription perfect, Hindi still completely garbled — auto-detect choosing random languages

### Iteration 2: Simplified Pipeline (Much Better!)
- **Disabled NR** (`ENABLE_NOISE_REDUCTION=false`) — DeepFilterNet3 resampling artifacts hurt Hindi phonemes
- **Forced `WHISPER_LANGUAGE=hi`** — THE critical fix. Eliminates catastrophic wrong language detection.
- **Increased VAD hangover** (7→18 chunks, ~700ms→~1800ms) — merges speech into 3-10s segments
- **Disabled Whisper internal VAD** (`vad_filter=False`) — redundant with Silero, was cutting speech
- **Increased ASR min duration** (0.5s→1.0s) — prevents garbage from very short segments

### Physical Phone Test Results (Iteration 2)

| # | Duration | Transcript | Quality |
|---|----------|-----------|---------|
| 1 | 2.80s | "कहां परर्जान है माम आपको." | Poor (garbled) |
| 2 | 4.08s | "OTP share karddee jameen ride start karnei hai." | Good (romanized) |
| 3 | 5.76s | "So, if you want to know what point..." | **Music** (false positive) |
| 4 | 3.12s | "You gotta stop living up here." | **Music** (false positive) |
| 5 | 4.80s | "सुनिए, यह wrong turn है, इस तरह से मत करिये." | **Excellent** |
| 6 | 2.24s | "jee bilgul" | OK (short) |
| 7 | 3.76s | "तो यह wrong turn है कौन से राज़ते से लेके जा रही हो?" | **Excellent** |
| 8 | 5.92s | "Stop stop, nahi nahi nahi, aise nahi..." | **Excellent** |
| 9 | 4.56s | "नहीं ये गलत रास्ता है, आप प्लीज मैप को फॉलो करिये." | **Excellent** |
| 10 | 10.16s | "आपको समझ नहीं आ रहा...otherwise I'll raise a complaint." | **Excellent** |
| 11 | 2.00s | "Nahim." | OK (short) |
| 12 | 6.40s | "यह मैं आपकी complain कर दूँगा...safe नहीं लग रहा." | **Excellent** |

**Summary:** 8/12 excellent (67%), 2/12 background music (17%), 1/12 garbled (8%), 1/12 OK-short (8%)

### Remaining Issue: Background Music as Speech
- Silero VAD triggered on music (confidence 0.43-0.96) — treats music as speech
- Whisper then hallucinates English lyrics for the music
- **Fix options:** Energy-based spectral filter, higher VAD threshold, or music detection model

### Classifier False Positives Observed
- "तो यह wrong turn है कौन से राज़ते से लेके जा रही हो?" → classified as verbal_abuse (0.933) — this is a safe navigation question
- "You are taking the wrong turn" → classified as verbal_abuse (0.653)
- Confirms the FP issue from Session 13 (28% FP rate on safe text)

### Files Modified

| File | Change |
|------|--------|
| `backend/.env` | `ENABLE_NOISE_REDUCTION=false`, `WHISPER_LANGUAGE=hi` |
| `backend/src/models/asr.py` | large-v3-turbo default, INITIAL_PROMPT, hallucination filtering, `vad_filter=False`, memory estimates |
| `backend/src/models/noise_reduction.py` | Added DeepFilterNetBackend class (available but disabled) |
| `backend/src/models/__init__.py` | Export DeepFilterNetBackend |
| `backend/src/core/config.py` | large-v3-turbo validator and default |
| `backend/src/pipeline/stages.py` | VAD hangover 7→18, ASR min 0.5→1.0s, float32 pass-through, AudioFormat import |
| `backend/requirements.txt` | deepfilternet>=0.5.0, faster-whisper>=1.0.0 |
| `mobile/lib/services/audio_service.dart` | voiceRecognition audio source, disabled autoGain/echo/noise |
| `mobile/lib/presentation/screens/enrollment/enrollment_screen.dart` | voiceRecognition audio source |

---

## Previous Session Status (Session 12 — Tier 2: Classifier Fine-Tuning)

### Objective
Fine-tune a threat classifier on real Hindi/Hinglish data to replace the untrained HingBERT stub (random weights → default SAFE). This was the core ML capability gap blocking real threat detection.

### Approach: 5-Model Comparison with Rigorous Evaluation

**Model Candidates Evaluated:**

| # | Model | HuggingFace ID | Params | Result |
|---|-------|----------------|--------|--------|
| 1 | MuRIL | `google/muril-base-cased` | 236M | Failed (torch CVE-2025-32434 blocks .bin loading) |
| 2 | **HingRoBERTa-Mixed** | `l3cube-pune/hing-roberta-mixed` | 278M | **Winner — F1-macro=0.916 ± 0.002 (CV)** |
| 3 | XLM-RoBERTa | `FacebookAI/xlm-roberta-base` | 278M | Partial (fold 5 serialization error) |
| 4 | mDeBERTa v3 | `microsoft/mdeberta-v3-base` | 276M | Failed (torch CVE) |
| 5 | IndicBERT v2 | `ai4bharat/IndicBERTv2-MLM-Sam-TLM` | 278M | Failed (torch CVE) |

**Why HingRoBERTa won:** XLM-RoBERTa further pre-trained on 52.93M Hinglish tweets (1.04B tokens). Handles both Devanagari and Roman script (matching Whisper ASR output). Most stable CV results (std=0.002).

### Training Pipeline

**Data Assembly:**
- 5 real datasets merged: HASOC 2019+2021, TRAC-1, Hindi Abusive (L3Cube), Jigsaw Multilingual, HateXplain
- 5,000 synthetic samples for ride-specific categories (kidnapping, intimidation, sexual_harassment)
- Total: 19,735 training samples (15,735 real + 4,000 synthetic), 2,967 validation samples

**6 Categories (multi-label):**
`safe` | `verbal_abuse` | `threat` | `sexual_harassment` | `intimidation` | `kidnapping`

**Loss Function — Weighted Asymmetric Loss (ASL):**
- γ+=0 (never discount real threats), γ-=4 (suppress easy negatives), clip=0.05
- Class-weighted via Effective Number of Samples (ENS, β=0.9999)
- Specifically designed to minimize false positives while preserving recall

**Hyperparameters:**
- LR: 2e-5, Batch: 32, Max length: 128 tokens, Epochs: 10
- Weight decay: 0.01, Warmup: 10%, Classification head dropout: 0.3
- Early stopping: patience=3, restore best checkpoint
- Mixed precision (fp16) on RTX 4070 Laptop GPU

**Overfitting Prevention (6-strategy defense):**
1. Stratified 80/10/10 split (synthetic in train+val only, test has real-only evaluation)
2. Early stopping (patience=3, monitor val F1-macro)
3. Regularization: weight decay 0.01 + dropout 0.3 + label smoothing 0.05
4. Cosine LR decay with linear warmup
5. Learning curve analysis (train vs val loss per epoch)
6. 5-fold stratified cross-validation for model selection

### Cross-Validation Results (HingRoBERTa, 5-Fold)

| Fold | F1-macro | Precision | Recall | Epochs |
|------|----------|-----------|--------|--------|
| 1 | 0.919 | 0.892 | 0.950 | 8 |
| 2 | 0.917 | 0.884 | 0.955 | 8 |
| 3 | 0.914 | 0.893 | 0.938 | 10 |
| 4 | 0.917 | 0.897 | 0.938 | 10 |
| 5 | 0.913 | 0.881 | 0.952 | 7 |
| **Mean** | **0.916 ± 0.002** | **0.889 ± 0.006** | **0.947 ± 0.007** | |

### Final Model Results (Combined Test Set, n=2,967)

| Category | Precision | Recall | F1 | AUC | Support |
|----------|-----------|--------|-----|-----|---------|
| safe | 0.776 | 0.826 | 0.800 | 0.938 | 892 |
| verbal_abuse | 0.834 | 0.903 | 0.867 | 0.938 | 1,286 |
| threat | 0.886 | 0.976 | 0.929 | 0.999 | 207 |
| sexual_harassment | 1.000 | 1.000 | 1.000 | 1.000 | 143 |
| intimidation | 0.996 | 1.000 | 0.998 | 1.000 | 234 |
| kidnapping | 0.997 | 1.000 | 0.999 | 1.000 | 329 |
| **Macro Average** | **0.915** | **0.951** | **0.932** | | |

### Real-Only Test Set Results (n=1,967 — no synthetic)

| Category | Precision | Recall | F1 | AUC | Support |
|----------|-----------|--------|-----|-----|---------|
| safe | 0.715 | 0.775 | 0.744 | 0.873 | 689 |
| verbal_abuse | 0.833 | 0.902 | 0.866 | 0.868 | 1,278 |
| threat | 0.469 | 0.821 | 0.597 | 0.990 | 28 |

Note: sexual_harassment, intimidation, kidnapping have 0 support in real test set (only exist in synthetic data). Performance on these categories is validated via synthetic-included evaluation.

### Acceptance Criteria

| Criterion | Target | Actual | Status |
|-----------|--------|--------|--------|
| F1-macro | >= 0.70 | **0.932** | ✅ PASS |
| Recall (threat+kidnapping) | >= 0.80 | **0.976 / 1.000** | ✅ PASS |
| Precision overall | >= 0.80 | **0.915** | ✅ PASS |
| CV stability (std) | < 0.05 | **0.002** | ✅ PASS |
| FP rate on safe text | < 0.15 | **0.281** | ❌ FAIL |

### Per-Category Optimal Thresholds

```json
{"safe": 0.5, "verbal_abuse": 0.4, "threat": 0.55, "sexual_harassment": 0.4, "intimidation": 0.3, "kidnapping": 0.3}
```

Safety-critical categories (kidnapping=0.3, intimidation=0.3) have lower thresholds to maximize recall.

### Integration Test Results (7/7 passed)

| Input | Expected | Actual | Inference |
|-------|----------|--------|-----------|
| "kitna time lagega" | SAFE | SAFE (0.999) | 10ms |
| "main tumhe maar dunga" | THREAT | THREAT (1.000) | 12ms |
| "yeh rasta galat hai mujhe kahan le ja rahe ho" | KIDNAPPING | KIDNAPPING (1.000) | 11ms |
| "chup raho warna bahut bura hoga" | INTIMIDATION | INTIMIDATION (0.998) | 13ms |
| "tujhe chodunga nahi" | VERBAL_ABUSE | VERBAL_ABUSE (0.996) | 15ms |
| "aaj mausam bahut achha hai" | SAFE | SAFE (0.986) | 12ms |
| "shut up you stupid woman" | VERBAL_ABUSE | VERBAL_ABUSE (0.999) | 11ms |

### Bugs Found & Fixed During Training

1. **Real validation set missing 3/6 categories**: Real data had 0 samples for sexual_harassment, intimidation, kidnapping → synthetic data split 80/20 into train/val
2. **Zombie training process**: Previous session's training still running on GPU, causing 17x slowdown → killed stale process
3. **Dropout Sequential wrapper corrupted weight keys**: `nn.Sequential(Dropout, classifier)` changed `classifier.X` to `classifier.1.X` → unwrap before save, remap existing weights
4. **Memory-mapped safetensors can't overwrite**: Save to temp file, delete original, rename

### Files Created

| File | Purpose |
|------|---------|
| `backend/training/__init__.py` | Training package init |
| `backend/training/requirements-train.txt` | Training-specific dependencies |
| `backend/training/config.py` | All hyperparameters, model configs, acceptance criteria |
| `backend/training/losses.py` | Asymmetric Loss + Weighted ASL implementations |
| `backend/training/prepare_dataset.py` | Download, merge, label-map 5 datasets |
| `backend/training/synthetic_data.py` | Generate 5K ride-specific synthetic samples |
| `backend/training/train.py` | 5-model CV training + final retrain |
| `backend/training/evaluate.py` | Per-category metrics, threshold optimization |
| `backend/training/export_model.py` | Export best model to runtime location |
| `backend/models/threat_classifier/` | Deployed model (1.1GB): config, weights, tokenizer, thresholds |

### Files Modified

| File | Change |
|------|--------|
| `backend/src/models/classifier.py` | Updated for fine-tuned model: sigmoid activation, per-category thresholds, local model loading, multi-label classification |
| `backend/src/core/config.py` | Added `classifier_model_path` setting |

### Areas Needing Improvement

> **Updated Feb 23, 2026 (Session 13):** Manual testing confirmed these issues. Model is stable for MVP; optimization deferred to Phase 11 (see IMPLEMENTATION-PLAN.md Section 13.1.4).

1. **Overfitting on Synthetic Categories (confirmed by manual testing)**: sexual_harassment, intimidation, kidnapping have 0 real samples — perfect F1 scores (1.000) reflect memorized templates, not generalization. Novel phrasings like "ye konsa rasta hai?" (benign route question) incorrectly trigger kidnapping because the model pattern-matches to synthetic route-deviation templates. Train-val loss gap 0.08-0.09 in folds 2+3 confirms memorization.

2. **FP Rate on Safe Text (28% vs 15% target)**: Nearly 1-in-3 safe sentences gets a false threat flag. Root cause: Asymmetric Loss (γ-=4) over-sensitizes the model. Fixes planned for Phase 11: diverse safe ride conversation data, threshold tuning, consecutive-detection requirement.

3. **Poor Generalization to Unseen Phrasings**: Model performs well on sentences similar to training data but struggles with novel Hindi/Hinglish expressions not in the 19,735-sample training set.

4. **Real-Only Test Performance on `threat` Category (F1=0.597)**: Low precision (0.47) on the small real threat test set (n=28). Model over-predicts threat on ambiguous real-world text.

5. **3/5 Models Could Not Be Evaluated**: MuRIL, mDeBERTa, IndicBERT blocked by PyTorch CVE-2025-32434. Upgrading to torch 2.6+ would enable comparison.

6. **Script Mismatch**: Whisper ASR outputs Roman transliterations but model was pre-trained on Devanagari + Roman. More Roman-script training data could improve performance.

### Previous Session Status (Session 11 — Tier 1 Fixes)

**All 5 Tier 1 Fixes Completed:**

1. **Whisper → Thread Pool** (`src/models/asr.py`) ✅
2. **Pipeline → DB Persistence** (`src/api/websocket.py`) ✅
3. **RVFM Enrollment Bridge** (`src/api/websocket.py`) ✅
4. **JWT Auth Validation** (`src/api/deps.py`, `src/core/config.py`) ✅
5. **Alembic Migrations** (`backend/alembic/`) ✅

See Session 11 log below for full details.

### Previous Session Status (Session 10 — Reality Audit)

#### What Actually Works
- ✅ Full pipeline POC: Audio → NR → VAD → ASR → RVFM → Aggregator → Classifier → WebSocket
- ✅ Physical device tested end-to-end (Xiaomi 21091116AI)
- ✅ Transcripts appear in mobile UI in real-time
- ✅ Keyword-based threat detection triggers alerts in mobile UI
- ✅ SOS button and "I'm Safe" dismissal working
- ✅ Backend architecture is clean (6-layer separation, async pipeline, ~950ms latency)

#### What Does NOT Work (Critical Gaps — being fixed in Session 11)
- **BROKEN: Pipeline never persists to DB** — Fix #2
- **BROKEN: RVFM always returns UNKNOWN** — Fix #3
- **BROKEN: HingBERT classifier untrained** — Tier 2 (not this session)
- **BROKEN: Whisper blocks event loop** — Fix #1
- **BROKEN: JWT auth is dev stub** — Fix #4
- **WEAK: Mobile is prototype-grade** — Tier 3 (not this session)
- **WEAK: Test coverage near-zero** — Tier 4 (not this session)

### Previous Session Successes (Still Valid)
- ✅ Flutter SDK v3.38.9 + Android SDK at `E:\Android_SDK`
- ✅ Backend ML pipeline running with CUDA GPU acceleration (RTX 4070)
- ✅ All ML models load (VAD, ASR, RVFM, Classifier, Noise Reduction)
- ✅ WebSocket connection stable between app and backend
- ✅ REST API endpoints working
- ✅ Audio streaming from physical phone continuous and stable

### To Resume Testing

1. **Start Backend (Terminal 1):**
   ```bash
   cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
   conda activate saferide
   python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   Wait for: "ML pipeline initialized and started"

2. **Set up ADB reverse (run once per USB connection):**
   ```bash
   E:\Android_SDK\platform-tools\adb.exe reverse tcp:8000 tcp:8000
   ```

3. **Run Flutter App on Physical Device (Terminal 2):**
   ```bash
   cd E:\ML_WORK\ML_WORK\SafeRide-V2\mobile
   flutter run
   ```

4. **Or Test Pipeline Directly (bypasses mobile app):**
   ```bash
   cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
   python test_audio_websocket.py
   ```

5. **Run Backend Tests (111 total):**
   ```bash
   cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
   conda activate saferide
   python -m pytest tests/ -v --cov=src --cov-report=term-missing
   ```

6. **Run Mobile Tests (11 total):**
   ```bash
   cd E:\ML_WORK\ML_WORK\SafeRide-V2\mobile
   flutter test
   ```

---

## Items Requiring Ashu's Input

### HIGH PRIORITY (Current Focus)

| Item | Description | Phase | Status |
|------|-------------|-------|--------|
| ~~Python Dependencies~~ | ~~Install backend dependencies~~ | P0 | ✅ Done (saferide venv) |
| ~~CUDA Verification~~ | ~~Verify CUDA for GPU acceleration~~ | P0 | ✅ Done - RTX 4070 detected |
| ~~Test API Endpoints~~ | ~~Start server and test via Swagger~~ | P4 | ✅ Done - APIs working |
| ~~Flutter SDK Installation~~ | ~~Install Flutter SDK~~ | P5 | ✅ Done (v3.38.9) |
| ~~Android Studio/SDK~~ | ~~Required for Flutter builds~~ | P5 | ✅ Done (E:\Android_SDK) |
| ~~Audio Pipeline Debug~~ | ~~Fix audio not flowing from app to backend~~ | P8 | ✅ Done (physical device) |
| Git LFS Setup | Configure for model files | P0 | Optional - needed before committing models |

### MEDIUM PRIORITY

| Item | Description | Phase | Action Required |
|------|-------------|-------|-----------------|
| ~~Physical Device Testing~~ | ~~Test with real microphone~~ | P8 | ✅ Done (Xiaomi 21091116AI) |
| Docker (Optional) | For containerized development | P0 | Optional - not required |
| Model Downloads | ML models auto-download on first run | P2 | ✅ Done (~3GB downloaded) |

### LOW PRIORITY

| Item | Description | Phase | Action Required |
|------|-------------|-------|-----------------|
| Firebase Setup | Push notifications via FCMBackend | P9 | Backend ready ✅ — needs `FCM_CREDENTIALS_PATH` + `FCM_PROJECT_ID` in .env |
| Twilio Setup | SMS alerts via TwilioSMSBackend | P9 | Backend ready ✅ — needs `TWILIO_ACCOUNT_SID` + `TWILIO_AUTH_TOKEN` + `TWILIO_PHONE_NUMBER` in .env |
| App Store Accounts | Play Store & App Store | P12 | Future - before release |

---

## Completed Tasks

### Phase 0: Project Setup & Infrastructure ✅

| Task ID | Task | Status |
|---------|------|--------|
| P0-001 | Create GitHub repository | ✅ Done |
| P0-003 | Create .gitignore | ✅ Done |
| P0-005 | Create README.md | ✅ Done |
| P0-006 | Create monorepo folder structure | ✅ Done |
| P0-007 | Setup backend/ Python project (pyproject.toml) | ✅ Done |
| P0-008 | Setup mobile/ Flutter project structure | ✅ Done |
| P0-009 | Setup models/ directory | ✅ Done |
| P0-010 | Setup docs/ with architecture | ✅ Done |
| P0-016 | Create Dockerfile for backend | ✅ Done |
| P0-017 | Create docker-compose.yml | ✅ Done |
| P0-020 | Create .env.example | ✅ Done |
| P0-021 | Create GitHub Actions workflow for backend | ✅ Done |
| P0-022 | Create GitHub Actions workflow for mobile | ✅ Done |

### Phase 1: Backend Core Development ✅

| Task ID | Task | Status |
|---------|------|--------|
| P1-001 | Implement config.py (Pydantic Settings) | ✅ Done |
| P1-002 | Implement logging.py (structured logging) | ✅ Done |
| P1-003 | Implement types.py (dataclasses, enums) | ✅ Done |
| P1-004 | Implement exceptions.py (custom exceptions) | ✅ Done |
| P1-005 | Write unit tests for core module | ✅ Done |
| P1-006 | Setup SQLAlchemy models | ✅ Done |
| P1-013 | Create base service class | ✅ Done |
| P1-014 | Implement RideService | ✅ Done |
| P1-015 | Implement SpeakerService (with RVFM matching) | ✅ Done |

### Phase 2: ML Pipeline Integration ✅

| Task ID | Task | Status |
|---------|------|--------|
| P2-001 | Create base model interface (ABC) | ✅ Done |
| P2-002 | Implement VAD wrapper (Silero VAD) | ✅ Done |
| P2-003 | Implement RNNoise wrapper | ✅ Done |
| P2-004 | Implement Whisper Small wrapper | ✅ Done |
| P2-005 | Implement HingBERT classifier wrapper | ✅ Done |
| P2-010 | Implement NoiseReductionStage | ✅ Done |
| P2-011 | Implement VADStage | ✅ Done |
| P2-012 | Implement ASRStage | ✅ Done |
| P2-013 | Implement ClassificationStage | ✅ Done |
| P2-016 | Implement PipelineOrchestrator | ✅ Done |
| P2-017 | Add parallel execution for RVFM + ASR | ✅ Done |

### Phase 3: RVFM Implementation ✅

| Task ID | Task | Status |
|---------|------|--------|
| P3-002 | Implement ECAPA-TDNN wrapper | ✅ Done |
| P3-015 | Implement RVFMStage | ✅ Done |
| P3-016 | Integrate into pipeline (parallel with ASR) | ✅ Done |

### Phase 4: API & WebSocket Development ✅

| Task ID | Task | Status |
|---------|------|--------|
| P4-001 | Create FastAPI application factory | ✅ Done |
| P4-002 | Setup CORS middleware | ✅ Done |
| P4-003 | Setup authentication middleware (JWT) | ⚠️ Dev stub only — accepts any token, production raises "not implemented" |
| P4-004 | Setup error handling middleware | ✅ Done |
| P4-005 | Setup request logging middleware | ✅ Done |
| P4-006 | Implement POST /api/v1/rides (create) | ✅ Done |
| P4-007 | Implement GET /api/v1/rides/{id} (read) | ✅ Done |
| P4-008 | Implement PUT /api/v1/rides/{id} (update) | ✅ Done |
| P4-009 | Implement DELETE /api/v1/rides/{id} (end) | ✅ Done |
| P4-010 | Implement GET /api/v1/rides (list) | ✅ Done |
| P4-011 | Implement POST /api/v1/speakers/{id}/enroll | ✅ Done |
| P4-012 | Implement GET /api/v1/speakers | ✅ Done |
| P4-013 | Handle audio upload (base64/multipart) | ✅ Done |
| P4-014 | Implement POST /api/v1/rides/{id}/alert | ✅ Done |
| P4-015 | Implement PUT /api/v1/rides/{id}/alert/cancel | ✅ Done |
| P4-016 | Implement GET /api/v1/rides/{id}/alerts | ✅ Done |
| P4-017 | Implement WebSocket connection handler | ✅ Done |
| P4-018 | Implement audio stream receiver | ✅ Done |
| P4-019 | Connect WebSocket to pipeline | ✅ Done |
| P4-020 | Implement result broadcaster | ✅ Done |
| P4-021 | Handle connection lifecycle | ✅ Done |

### Phase 5: Mobile App Foundation ✅ COMPLETE

| Task ID | Task | Status |
|---------|------|--------|
| P5-001 | Create app configuration (app_config.dart) | ✅ Done |
| P5-002 | Create app theme (app_theme.dart) | ✅ Done (CardThemeData fix) |
| P5-003 | Implement data models (ride_model.dart) | ✅ Done |
| P5-004 | Implement API service (api_service.dart) | ✅ Done |
| P5-005 | Implement WebSocket service (websocket_service.dart) | ✅ Done (audio_chunk format) |
| P5-006 | Implement Audio service (audio_service.dart) | ✅ Done (debug logging) |
| P5-007 | Create Home Screen (home_screen.dart) | ✅ Done |
| P5-008 | Create Ride Screen (ride_screen.dart) | ✅ Done |
| P5-009 | Update main.dart entry point | ✅ Done |
| P5-010 | Generate Android platform folder | ✅ Done (flutter create) |
| P5-011 | Configure Android permissions | ✅ Done (INTERNET, RECORD_AUDIO, LOCATION, etc.) |
| P5-012 | Configure build.gradle.kts | ✅ Done (desugaring, minSdk 21) |
| P5-013 | Fix package dependencies | ✅ Done (record ^6.0.0, notifications ^18.0.0) |
| P5-014 | Deploy to Android emulator | ✅ Done |
| P5-015 | Test on physical Android device | ✅ Done (Xiaomi 21091116AI via ADB reverse) |

### Phase 8: Integration Testing 🔄 (IN PROGRESS — Honest: 60%)

| Task ID | Task | Status |
|---------|------|--------|
| P8-001 | Backend health check working | ✅ Done |
| P8-002 | ML pipeline initializes on startup | ✅ Done (ENABLE_PIPELINE_ON_STARTUP=true) |
| P8-003 | CUDA GPU acceleration verified | ✅ Done (RTX 4070) |
| P8-004 | WebSocket connection established | ✅ Done |
| P8-005 | Audio streaming from app to backend | ✅ Done (physical device, continuous) |
| P8-006 | VAD speech detection working | ✅ Done (sample-count duration fix) |
| P8-007 | ASR transcription working | ⚠️ Works but blocks event loop (needs thread pool) |
| P8-008 | Threat classification working | ✅ Done — HingRoBERTa fine-tuned (F1-macro=0.932), keyword tier + BERT tier both active |
| P8-009 | Results sent back to app via WebSocket | ✅ Done (transcripts + threats in UI) |
| P8-010 | Pipeline results persisted to DB | ✅ Done (Session 11) — TranscriptLog/ThreatLog writes via pipeline callbacks |
| P8-011 | RVFM identifies speakers from enrollment | ✅ Done (Session 11) — Loads enrolled speakers on WebSocket connect |
| P8-012 | Full end-to-end happy path test | ✅ Done (physical device, Feb 6) |
| P8-013 | Error recovery and reconnection | ✅ Done (Session 14) — Exponential backoff 1s→30s cap, unlimited retries |
| P8-014 | Offline/degraded mode | ❌ NOT DONE — Not started |

### Phase 9: Alert System ✅ (Session 16)

| Task ID | Task | Status |
|---------|------|--------|
| P9-001 | Notification backend interface (ABC) | ✅ Done |
| P9-002 | Console notification backend (dev/test) | ✅ Done |
| P9-003 | Twilio SMS backend | ✅ Done (needs API keys to activate) |
| P9-004 | Firebase Cloud Messaging backend | ✅ Done (needs credentials to activate) |
| P9-005 | NotificationService orchestrator | ✅ Done |
| P9-006 | Emergency contacts API (GET/PUT/DELETE) | ✅ Done |
| P9-007 | Wire notifications into alert trigger flow | ✅ Done |
| P9-008 | Wire notifications into pipeline threat detection | ✅ Done |
| P9-009 | Backend auto-escalation (30s countdown) | ✅ Done |
| P9-010 | Escalation cancellation ("I'm Safe") | ✅ Done |
| P9-011 | Mobile local notifications on threat | ✅ Done |
| P9-012 | Notification config in settings | ✅ Done |

### Phase 10: Testing ✅ (Session 16)

| Task ID | Task | Status |
|---------|------|--------|
| P10-001 | Test infrastructure (conftest.py, fixtures) | ✅ Done |
| P10-002 | Rides API endpoint tests (11) | ✅ Done |
| P10-003 | Alerts API endpoint tests (11) | ✅ Done |
| P10-004 | Speakers API endpoint tests (8) | ✅ Done |
| P10-005 | RideService + SpeakerService unit tests (18) | ✅ Done |
| P10-006 | Auth dependency tests (5) | ✅ Done |
| P10-007 | Notification service tests (11) | ✅ Done |
| P10-008 | Core module tests (36, pre-existing) | ✅ Done |
| P10-009 | AlertScreen widget tests (4) | ✅ Done |
| P10-010 | RideScreen widget tests (6) | ✅ Done |
| P10-011 | Login widget test (1, pre-existing) | ✅ Done |

---

## File Structure (Current State)

```
SafeRide-V2/
├── .github/workflows/ci.yml          ✅
├── .gitignore                        ✅
├── LICENSE                           ✅
├── README.md                         ✅
├── ProjectProgress.md                ✅ (this file)
├── docker-compose.yml                ✅
│
├── backend/
│   ├── Dockerfile                    ✅
│   ├── pyproject.toml                ✅
│   ├── requirements.txt              ✅
│   ├── .env.example                  ✅
│   ├── src/
│   │   ├── __init__.py               ✅
│   │   ├── main.py                   ✅ (FastAPI app with routers)
│   │   │
│   │   ├── core/                     ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── config.py             ✅ (Pydantic settings)
│   │   │   ├── logging.py            ✅ (Loguru setup)
│   │   │   ├── types.py              ✅ (Enums, dataclasses)
│   │   │   └── exceptions.py         ✅ (Custom exceptions)
│   │   │
│   │   ├── db/                       ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── base.py               ✅ (SQLAlchemy async)
│   │   │   └── models.py             ✅ (User, Ride, Speaker, Alert)
│   │   │
│   │   ├── services/                 ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── base.py               ✅ (BaseService CRUD)
│   │   │   ├── ride_service.py       ✅ (Ride management)
│   │   │   ├── speaker_service.py    ✅ (RVFM matching)
│   │   │   └── notification/         ✅ NEW! (Session 16)
│   │   │       ├── __init__.py       ✅
│   │   │       ├── base.py           ✅ (NotificationBackend ABC)
│   │   │       ├── console.py        ✅ (Console backend)
│   │   │       ├── service.py        ✅ (NotificationService)
│   │   │       ├── twilio_backend.py ✅ (Twilio SMS)
│   │   │       └── fcm_backend.py    ✅ (Firebase Cloud Messaging)
│   │   │
│   │   ├── models/                   ✅ ML WRAPPERS COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── base.py               ✅ (BaseModel, ModelManager)
│   │   │   ├── vad.py                ✅ (SileroVAD)
│   │   │   ├── asr.py                ✅ (WhisperASR)
│   │   │   ├── speaker_encoder.py    ✅ (ECAPASpeakerEncoder)
│   │   │   ├── classifier.py         ✅ (HingBERTClassifier)
│   │   │   └── noise_reduction.py    ✅ (DeepFilterNet3, RNNoise, Spectral, Adaptive — NR DISABLED in pipeline)
│   │   │
│   │   ├── pipeline/                 ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── base.py               ✅ (PipelineStage base)
│   │   │   ├── stages.py             ✅ (All stages including NoiseReduction)
│   │   │   └── orchestrator.py       ✅ (Pipeline orchestrator)
│   │   │
│   │   ├── api/                      ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── deps.py               ✅ (Dependencies, auth, notification service)
│   │   │   ├── schemas.py            ✅ (Pydantic request/response + EmergencyContact)
│   │   │   ├── rides.py              ✅ (Rides CRUD endpoints)
│   │   │   ├── speakers.py           ✅ (Speaker enrollment endpoints)
│   │   │   ├── alerts.py             ✅ (Alert management + auto-escalation + notifications)
│   │   │   ├── emergency_contacts.py ✅ NEW! (Session 16)
│   │   │   └── websocket.py          ✅ (WebSocket audio streaming + threat notifications)
│   │   │
│   │   └── utils/                    📋 PLANNED
│   │       └── __init__.py           ✅
│   │
│   ├── training/                      ✅ NEW! Tier 2 training pipeline
│   │   ├── __init__.py               ✅
│   │   ├── requirements-train.txt    ✅ (datasets, sklearn, accelerate, etc.)
│   │   ├── config.py                 ✅ (All hyperparams + model configs)
│   │   ├── losses.py                 ✅ (Asymmetric Loss + Weighted ASL)
│   │   ├── prepare_dataset.py        ✅ (Download + merge 5 real datasets)
│   │   ├── synthetic_data.py         ✅ (5K ride-specific synthetic samples)
│   │   ├── train.py                  ✅ (5-model CV + final retrain)
│   │   ├── evaluate.py               ✅ (Per-category metrics + thresholds)
│   │   ├── export_model.py           ✅ (Export best model → models/threat_classifier/)
│   │   └── outputs/                  ✅ (model_comparison.json, evaluation_results.json, etc.)
│   │
│   ├── models/
│   │   └── threat_classifier/        ✅ NEW! Deployed fine-tuned model (1.1GB)
│   │       ├── config.json           ✅
│   │       ├── model.safetensors     ✅ (HingRoBERTa weights)
│   │       ├── tokenizer.json        ✅
│   │       ├── optimal_thresholds.json ✅
│   │       └── training_metadata.json ✅
│   │
│   ├── tests/                        ✅ EXPANDED (Session 16)
│   │   ├── __init__.py               ✅
│   │   ├── conftest.py               ✅ NEW! (Fixtures: DB, services, app, client)
│   │   ├── test_core.py              ✅ (36 tests — settings, enums, types, exceptions)
│   │   ├── test_services.py          ✅ NEW! (18 tests — RideService, SpeakerService)
│   │   ├── test_api_rides.py         ✅ NEW! (11 tests — rides endpoints)
│   │   ├── test_api_alerts.py        ✅ NEW! (11 tests — alerts endpoints)
│   │   ├── test_api_speakers.py      ✅ NEW! (8 tests — speakers endpoints)
│   │   ├── test_auth.py              ✅ NEW! (5 tests — JWT/dev auth)
│   │   └── test_notification.py      ✅ NEW! (11 tests — notification backends + service)
│   └── test_audio_websocket.py       ✅ (Pipeline test script)
│
├── mobile/
│   ├── pubspec.yaml                  ✅
│   ├── android/                      ⏸️ (Needs: flutter create . --platforms=android)
│   ├── lib/
│   │   ├── main.dart                 ✅ (App entry point with SafeRideApp)
│   │   ├── core/
│   │   │   ├── config/
│   │   │   │   └── app_config.dart   ✅ (API URLs, audio settings)
│   │   │   └── theme/
│   │   │       └── app_theme.dart    ✅ (Colors, threat level colors)
│   │   ├── data/
│   │   │   └── models/
│   │   │       └── ride_model.dart   ✅ (Ride, Alert, Vehicle models)
│   │   ├── services/
│   │   │   ├── api_service.dart      ✅ (REST API client with Dio)
│   │   │   ├── websocket_service.dart ✅ (Real-time streaming + threat notifications)
│   │   │   ├── audio_service.dart    ✅ (Mic capture & streaming)
│   │   │   └── notification_service.dart ✅ NEW! (Session 16 — local notifications)
│   │   └── presentation/
│   │       └── screens/
│   │           ├── home/
│   │           │   └── home_screen.dart  ✅ (Start ride, recent rides)
│   │           └── ride/
│   │               └── ride_screen.dart  ✅ (Monitoring, SOS, transcripts)
│   └── test/                         ✅ EXPANDED (Session 16)
│       ├── widget_test.dart          ✅ (1 test — login screen)
│       └── screens/
│           ├── alert_screen_test.dart ✅ NEW! (4 tests)
│           └── ride_screen_test.dart  ✅ NEW! (6 tests)
│
├── models/                           ✅ (placeholder, models download on first use)
├── scripts/
│   └── init-db.sql                   ✅
├── deployments/                      ✅ (placeholder)
│
└── docs/
    ├── ARCHITECTURE.md               ✅
    ├── IMPLEMENTATION-PLAN.md        ✅
    ├── API-TESTING-GUIDE.md          ✅ (NEW!)
    └── CONTRIBUTING.md               ✅
```

---

## Implementation Summary

### Backend Core (Phase 1) - COMPLETE

**Configuration System (`src/core/config.py`):**
- Pydantic Settings with environment variable support
- All audio, model, pipeline, WebSocket, database, Redis settings
- Validation for critical parameters
- Computed properties (audio_chunk_samples, is_production)

**Type System (`src/core/types.py`):**
- Enums: AudioFormat, ThreatLevel, RideStatus, SpeakerRole, EventType, ModelType
- Dataclasses: AudioChunkData, TranscriptSegment, ThreatAssessment, SpeakerProfile, RideSession, PipelineEvent
- Type aliases for embeddings, timestamps, etc.

**Exception Hierarchy (`src/core/exceptions.py`):**
- Base SafeRideError with code, message, details
- Pipeline errors (stage, timeout)
- Model errors (not found, load, inference)
- Audio errors (format, capture)
- Speaker errors (enrollment, identification)
- API errors (validation, auth, not found)
- Ride errors (not found, state)

**Database Models (`src/db/models.py`):**
- User: accounts with emergency contacts
- Speaker: voice profiles with binary embeddings
- Ride: sessions with threat tracking
- Alert: alert records with countdown
- TranscriptLog: transcript segments
- ThreatLog: threat assessments

**Services (`src/services/`):**
- BaseService: generic CRUD operations
- RideService: ride lifecycle management
- SpeakerService: RVFM matching, enrollment

### ML Models (Phase 2) - COMPLETE

**Model Wrappers Implemented:**

1. **NoiseReductionModel** (`models/noise_reduction.py`)
   - DeepFilterNetBackend: Deep learning NR at 48kHz (NEW, Session 15)
   - RNNoiseONNX: ONNX-based RNNoise (best quality)
   - SpectralNoiseReduction: Python-native fallback (noisereduce)
   - AdaptiveNoiseReduction: Custom hybrid approach
   - Factory function `create_noise_reduction()` with auto-selection
   - **Currently DISABLED** — resampling artifacts degrade Hindi phoneme recognition
   - ~15ms latency

2. **SileroVAD** (`models/vad.py`):
   - Voice activity detection
   - Streaming support via VADIterator
   - Speech timestamps extraction
   - ~13ms latency

3. **WhisperASR** (`models/asr.py`):
   - faster-whisper with CTranslate2
   - **Model: large-v3-turbo** (809M params, ~2.5GB VRAM float16)
   - **Language forced to Hindi** (`WHISPER_LANGUAGE=hi`) — auto-detect fails on short clips
   - Hindi/English/Hinglish code-mixed support (outputs Devanagari + English)
   - Hallucination filtering (regex patterns, confidence checks, repetition detection)
   - Initial prompt for Hinglish style conditioning
   - ~500-800ms latency

4. **ECAPASpeakerEncoder** (`models/speaker_encoder.py`):
   - 192-dim speaker embeddings
   - SpeechBrain ECAPA-TDNN
   - Cosine similarity matching
   - ~40ms latency

5. **HingRoBERTa Classifier** (`models/classifier.py`):
   - Fine-tuned `l3cube-pune/hing-roberta-mixed` on 19,735 Hindi/Hinglish samples
   - Multi-tier: keywords (Tier 1, <1ms) + fine-tuned transformer (Tier 2, ~12ms)
   - 6 categories: safe, verbal_abuse, threat, sexual_harassment, intimidation, kidnapping
   - Multi-label with per-category thresholds + Asymmetric Loss training
   - F1-macro: 0.932 on test set, ~12ms inference (GPU)

### Pipeline (Phase 2 & 3) - COMPLETE

**Pipeline Stages (`src/pipeline/stages.py`):**
1. **NoiseReductionStage**: Background noise removal (NEW!)
   - Engine, road, wind noise reduction
   - Multiple backend options
   - Graceful fallback on errors

2. **VADStage**: Voice activity detection with Silero VAD
   - Speech start/end detection
   - Audio buffering during speech
   - State machine for streaming

3. **ASRStage**: Speech-to-text with Whisper
   - Automatic transcription
   - Language detection
   - TranscriptSegment output

4. **RVFMStage**: Speaker identification with ECAPA-TDNN
   - Real-time embedding extraction
   - Cosine similarity matching
   - Runs parallel with ASR

5. **ClassificationStage**: Threat detection with HingBERT
   - Multi-tier classification (keywords + BERT)
   - ThreatAssessment output
   - Category detection

6. **AggregatorStage**: Combines parallel results
   - Merges ASR + RVFM outputs
   - Timeout handling for slow RVFM

**Pipeline Architecture (Session 15 — NR disabled, simplified):**
```
Audio Input → VAD (Silero, 1.8s hangover) → [ASR | RVFM parallel] → Aggregator → Classifier → Output
                                              └──────────────────┘
                                                   ~800ms total

Latency Budget:
- VAD: ~13ms (+ 1.8s silence hangover before emitting segment)
- RVFM: ~40ms  ┐
- ASR: ~500-800ms  ├─ Parallel (~800ms)
- Classifier: ~12ms
─────────────────────
Total: ~850ms from speech end to result (+ 1.8s silence hangover)

Note: NR stage (DeepFilterNet3) exists but DISABLED — resampling artifacts
degrade Hindi phoneme recognition. Whisper large-v3-turbo is robust to noise.
```

### API & WebSocket (Phase 4) - COMPLETE (NEW!)

**REST Endpoints (`src/api/`):**

1. **Rides API** (`api/rides.py`):
   - `POST /api/v1/rides` - Create new ride
   - `GET /api/v1/rides/{id}` - Get ride details
   - `PUT /api/v1/rides/{id}` - Update ride
   - `DELETE /api/v1/rides/{id}` - End ride
   - `GET /api/v1/rides` - List user rides
   - `POST /api/v1/rides/{id}/start` - Start ride
   - `GET /api/v1/rides/active/current` - Get active ride

2. **Speakers API** (`api/speakers.py`):
   - `POST /api/v1/speakers` - Create speaker profile
   - `GET /api/v1/speakers` - List speakers
   - `GET /api/v1/speakers/{id}` - Get speaker
   - `POST /api/v1/speakers/{id}/enroll` - Enroll with base64 audio
   - `POST /api/v1/speakers/{id}/enroll/audio` - Enroll with file upload
   - `DELETE /api/v1/speakers/{id}/enrollment` - Clear enrollment
   - `DELETE /api/v1/speakers/{id}` - Delete speaker

3. **Alerts API** (`api/alerts.py`):
   - `POST /api/v1/rides/{id}/alert` - Trigger alert
   - `PUT /api/v1/rides/{id}/alert/cancel` - Cancel alert
   - `GET /api/v1/rides/{id}/alerts` - List alerts
   - `GET /api/v1/rides/{id}/alert/active` - Get active alert
   - `POST /api/v1/rides/{id}/alert/escalate` - Escalate to emergency

**WebSocket (`api/websocket.py`):**
- `ws://host/ws/audio/{ride_id}` - Audio streaming with pipeline
- `ws://host/ws/events/{ride_id}` - Events only (monitoring)
- Connection manager for multiple rides
- Real-time transcript/threat broadcasting
- Pipeline integration with callbacks

4. **Emergency Contacts API** (`api/emergency_contacts.py`) — NEW Session 16:
   - `GET /api/v1/users/me/emergency-contacts` - List contacts
   - `PUT /api/v1/users/me/emergency-contacts` - Set/replace all (max 5)
   - `DELETE /api/v1/users/me/emergency-contacts` - Clear all

**Request/Response Schemas (`api/schemas.py`):**
- RideCreateRequest, RideResponse, RideListResponse
- SpeakerCreateRequest, SpeakerEnrollRequest, SpeakerResponse
- AlertTriggerRequest, AlertCancelRequest, AlertResponse
- EmergencyContact, EmergencyContactsRequest, EmergencyContactsResponse (NEW Session 16)
- WebSocket message schemas (WSAudioChunk, WSTranscript, WSThreatAlert)
- PipelineStatusResponse

**Dependencies (`api/deps.py`):**
- Database session injection
- User authentication (JWT with dev fallback)
- Service injection (RideService, SpeakerService, NotificationService)

### Notification System (Phase 9) - NEW Session 16

**Notification Backend Architecture (`services/notification/`):**
- `NotificationBackend` abstract interface: `send_sms()`, `send_push()`, `is_available()`
- `NotificationResult` dataclass for tracking delivery
- `ConsoleNotificationBackend` — logs all notifications (dev/test, always available)
- `TwilioSMSBackend` — Twilio Python SDK, graceful degradation when unconfigured
- `FCMBackend` — Firebase Admin SDK, graceful degradation when unconfigured
- `NotificationService` orchestrator — fetches contacts from DB, dispatches to backends, updates Alert tracking

**Auto-Escalation (`api/alerts.py`):**
- 30-second countdown via `asyncio.create_task()` + sleep
- Auto-escalates: `threat_level=CRITICAL`, `ride.status=EMERGENCY`, sends escalation notifications
- Cancellable when user presses "I'm Safe"
- Task tracking via `_escalation_tasks: dict[str, asyncio.Task]`

### Mobile App Foundation (Phase 5) - 75% COMPLETE

**Configuration (`lib/core/config/app_config.dart`):**
- API base URL configuration (localhost for emulator, IP for physical device)
- WebSocket URL configuration
- Audio settings: 16kHz sample rate, mono, 16-bit PCM
- Chunk duration: 100ms for streaming
- Connection timeouts and reconnect delays

**Theme (`lib/core/theme/app_theme.dart`):**
- Light and dark theme support
- Primary color: Deep Purple
- Threat level colors: Safe (green), Low (yellow), Medium (orange), High (red), Critical (dark red)
- Helper method: `getThreatLevelColor(String level)`

**Data Models (`lib/data/models/ride_model.dart`):**
- `RideModel`: ID, status, timestamps, threat level, vehicle info
- `AlertModel`: ID, ride ID, threat level, reason, timestamps
- `VehicleInfoModel`: License plate, optional details
- `RideCreateRequest`: Request schema for creating rides
- Enums: `RideStatus` (pending, active, completed, cancelled)

**API Service (`lib/services/api_service.dart`):**
- Singleton pattern with Dio HTTP client
- CRUD operations for rides: create, get, list, start, end
- Speaker enrollment with base64 audio upload
- Alert management: trigger, cancel
- Error handling with exceptions

**WebSocket Service (`lib/services/websocket_service.dart`):**
- Real-time connection to `/ws/audio/{ride_id}`
- Message types: transcript, threat, speaker, status, error
- Audio streaming with base64 encoding
- Auto-reconnect with exponential backoff (max 5 attempts)
- Connection status stream for UI updates

**Audio Service (`lib/services/audio_service.dart`):**
- Microphone permission handling
- Recording with `record` package
- PCM16 encoding at 16kHz, mono
- **Android `voiceRecognition` audio source** (hardware-optimized for ASR, better 1m+ pickup)
- Auto gain, echo cancel, noise suppress **disabled** (ML pipeline handles audio processing)
- Streams audio chunks directly to WebSocket

**Home Screen (`lib/presentation/screens/home/home_screen.dart`):**
- Start new ride button with shield icon
- Active ride card (if ride in progress)
- System status indicator ("System Ready")
- Recent rides list with status and duration
- Pull-to-refresh functionality

**Ride Screen (`lib/presentation/screens/ride/ride_screen.dart`):**
- Large threat level indicator with color coding
- Recording status (active/paused)
- Real-time transcript list (last 50 segments)
- Each transcript shows: speaker, text, threat level, timestamp
- Control buttons: End Ride, Pause/Start, SOS
- Threat alert dialog with "I'm Safe" and "Alert Now" options
- Connection status indicator in app bar

**Mobile Architecture:**
```
User Interaction
      ↓
┌─────────────────────────────────────────┐
│  Presentation Layer (Screens/Widgets)    │
│  - HomeScreen (start ride)               │
│  - RideScreen (monitoring)               │
└─────────────────────────────────────────┘
      ↓
┌─────────────────────────────────────────┐
│  Services Layer                          │
│  - ApiService (REST calls)               │
│  - WebSocketService (real-time)          │
│  - AudioService (mic capture)            │
└─────────────────────────────────────────┘
      ↓
┌─────────────────────────────────────────┐
│  Data Layer                              │
│  - Models (RideModel, AlertModel)        │
│  - Config (AppConfig)                    │
└─────────────────────────────────────────┘
      ↓
   Backend API
```

---

## Next Steps — Reality-Based Priority Order

> **Principle:** Fix what's broken before building new features. The implementation plan phases (0-12) remain the roadmap, but the execution order below reflects what the codebase actually needs.

### TIER 1: Fix What's Broken (Backend — ~3-4 days)

These aren't new features. These are things the system claims to do but doesn't.

| # | Task | Est. | Unblocks | Phase |
|---|------|------|----------|-------|
| 1 | **Pipeline → DB Persistence Bridge** | 0.5d | Ride history, analytics, classifier retraining, alert system | P2/P8 |
| 2 | **RVFM Enrollment Bridge** (load speaker embeddings on ride start) | 1d | Speaker-aware threats, "who said what" in transcripts | P3/P8 |
| 3 | **Move Whisper to Thread Pool** (`asyncio.to_thread()`) | 0.5d | Real-time responsiveness, concurrent rides | P2 |
| 4 | **JWT Auth Implementation** (replace dev stub in deps.py) | 1d | Multi-user, production deploy, data isolation | P4 |
| 5 | **Alembic Migrations Setup** | 0.5d | Safe schema evolution | P1 |

**Why this order:** Everything downstream (ride history, alerts, retraining) is blocked by #1. RVFM (#2) is the entire differentiator of this product. Whisper (#3) is a ticking bomb for concurrent use. Auth (#4) blocks any deployment. Alembic (#5) prevents future pain.

### TIER 2: Make the ML Actually Work — ✅ COMPLETE (Session 12)

| # | Task | Est. | Status | Phase |
|---|------|------|--------|-------|
| 6 | **HingRoBERTa Fine-Tuning** | 5-7d | ✅ **DONE** — F1-macro=0.932, deployed to `models/threat_classifier/` | P2 |

**What works now:**
- Tier 1: Keyword matching detects explicit threat phrases (<1ms)
- Tier 2: Fine-tuned HingRoBERTa classifies 6 threat categories (~12ms)
- Per-category thresholds optimized for safety-critical recall
- Multi-label: text can trigger multiple categories simultaneously

**What needs improvement:**
- FP rate on safe text: 28% vs 15% target (main remaining gap)
- Real `threat` category precision: 0.47 on small real test set (n=28)
- 3/6 categories only validated on synthetic data

### TIER 3: Mobile Hardening (~3-4 days)

| # | Task | Est. | Notes | Phase |
|---|------|------|-------|-------|
| 7 | **Clean up dependency bloat** (remove 13 unused pubspec deps, delete empty dirs) | 0.5d | Reduces APK size, build time, confusion | P5/P6 |
| 8 | **State management decision** (keep setState + remove flutter_bloc, OR migrate to Riverpod) | 2d | Recommendation: keep setState for now, migrate when adding more screens | P6 |
| 9 | **Add missing screens** (Speaker Enrollment, Settings, Ride History Detail) | 2d | Requires Tier 1 persistence fix for history screen | P6 |

### TIER 4: Alert System & Testing ✅ COMPLETE (Session 16)

| # | Task | Status | Notes |
|---|------|--------|-------|
| 10 | **Real Alerts** (auto-escalation, SMS via Twilio, push via FCM, countdown timer) | ✅ Done | Pluggable backends, auto-escalation, emergency contacts API, mobile local notifications |
| 11 | **Integration + API Tests** (pytest fixtures for DB + pipeline, full flow tests) | ✅ Done | 100 backend tests + 11 mobile tests = 111 total. 36% backend line coverage. |

### TIER 5: Deferred (Not Blocking MVP)

| Phase | Reason to Defer |
|-------|----------------|
| Phase 7: On-Device ML | Offline mode is a V3 feature. Server processing works. |
| Phase 11: Optimization | Premature until system works correctly. |
| Phase 12: Deployment | Premature until tested. |
| Redis integration | Only matters for multi-instance scaling. |

### Remaining Items (Not in Tiers)

| # | Task | Priority | Notes |
|---|------|----------|-------|
| 12 | **Music-as-speech rejection** | Medium | Silero VAD triggers on background music. Needs energy-based filter or VAD threshold tuning. |
| 13 | **Classifier FP rate reduction** (28% → 15%) | Medium | More diverse safe ride conversation data, threshold tuning, consecutive-detection requirement. |
| 14 | **Twilio/FCM activation** | Low | Backends built — just needs API keys in .env |
| 15 | **Pipeline/models test coverage** | Low | Currently 0% on pipeline/models (36% overall). Would need mock ML models. |

### Critical Path Visualization

```
TIER 1 ✅    TIER 2 ✅    TIER 3 ✅    STT ✅       TIER 4 ✅
──────────   ──────────   ──────────   ──────────   ─────────────────
[1-5 Fixes]→[HingBERT]→[Mobile]→[STT Overhaul]→[Alert System]
     ✅          ✅         ✅          ✅          [111 Tests]
                                                        ✅

                                                   TIER 5 (NEXT) →
                                                   [Music Rejection]
                                                   [Classifier FP Fix]
                                                   [Optimization]
                                                   [Deployment]

                                                   ← YOU ARE HERE
```

---

## Testing Instructions

### Run Backend Tests (100 tests)
```bash
cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
conda activate saferide
python -m pytest tests/ -v --cov=src --cov-report=term-missing
```

### Run Mobile Tests (11 tests)
```bash
cd E:\ML_WORK\ML_WORK\SafeRide-V2\mobile
flutter test
```

### Start Backend Server (Development)
```bash
cd E:/ML_WORK/ML_WORK/SafeRide-V2/backend
pip install -r requirements.txt
python -m src.main
# Server at http://localhost:8000
# API docs at http://localhost:8000/docs
```

### Test API Endpoints
```bash
# Health check
curl http://localhost:8000/health

# Create a ride (development mode - no auth required)
curl -X POST http://localhost:8000/api/v1/rides \
  -H "Content-Type: application/json" \
  -d '{"vehicle_info": {"license_plate": "ABC123"}}'

# List rides
curl http://localhost:8000/api/v1/rides

# WebSocket test (use wscat or similar)
wscat -c ws://localhost:8000/ws/audio/test-ride-id
```

### Docker Development (Optional)
```bash
cd E:/ML_WORK/ML_WORK/SafeRide-V2
docker-compose up -d
# Backend at http://localhost:8000
# Redis Commander at http://localhost:8081
# pgAdmin at http://localhost:5050
```

---

## Session Log

### Session 16: February 24, 2026 — Tier 4: Alert System + Testing
- **Built pluggable notification system**: NotificationBackend ABC → ConsoleNotificationBackend (dev), TwilioSMSBackend, FCMBackend
- **Built NotificationService orchestrator**: fetches contacts, dispatches SMS/push, updates Alert.notifications_sent tracking
- **Built Emergency Contact API**: GET/PUT/DELETE `/api/v1/users/me/emergency-contacts` (max 5, E.164 phone validation)
- **Wired notifications into alert flow**: trigger_alert (HIGH+), escalate_alert, pipeline threat detection
- **Built backend auto-escalation**: 30s asyncio countdown task, auto-escalates to CRITICAL/EMERGENCY, cancellable via "I'm Safe"
- **Built mobile local notifications**: flutter_local_notifications with high-priority Android channel, vibration, shown on threat_alert WS messages
- **Built test infrastructure**: conftest.py with in-memory SQLite, async fixtures, httpx AsyncClient, FastAPI dependency overrides
- **Wrote 64 new backend tests**: API (rides 11, alerts 11, speakers 8), services (18), auth (5), notification (11)
- **Wrote 10 new mobile widget tests**: AlertScreen (4), RideScreen (6)
- **Result**: 111 tests total (100 backend + 11 mobile), all passing, 36% backend line coverage
- **14 files created, 11 files modified**

### Session 15: February 23, 2026 — STT Quality Overhaul

**Duration:** Extended session (2 context windows)

**Objective:** Fix garbage Hindi/Hinglish transcription quality on physical phone testing

**Completed:**

1. **Root Cause Investigation:**
   - Traced full audio pipeline from phone mic to Whisper output
   - Identified `.env` overrides (`WHISPER_MODEL=small`, `WHISPER_LANGUAGE=hi`) were bypassing all code defaults
   - Identified that Whisper auto-detect fails catastrophically on <3s Hindi clips

2. **Tier A+B Implementation (Iteration 1):**
   - Upgraded Whisper: small → large-v3-turbo (809M params, faster-whisper>=1.0.0)
   - Added DeepFilterNet3 noise reduction backend (16kHz→48kHz→16kHz)
   - Added `voiceRecognition` Android audio source (disables Android's built-in AGC/NS/echo)
   - Added hallucination filtering (5 regex patterns, per-segment confidence checks, repetition detection)
   - Added float32 pipeline pass-through between NR and VAD stages
   - Added `INITIAL_PROMPT` for Hinglish style conditioning
   - Updated `.env`, `config.py` validators, `requirements.txt`
   - **Result:** English transcription perfect, Hindi still garbage (auto-detect choosing wrong languages)

3. **Simplified Pipeline (Iteration 2 — final working version):**
   - Disabled NR (`ENABLE_NOISE_REDUCTION=false`) — resampling artifacts degraded Hindi
   - Forced `WHISPER_LANGUAGE=hi` — **THE critical fix** for Hindi transcription
   - Increased VAD silence hangover (7→18 chunks, ~1.8s) — produces 3-10s segments
   - Disabled Whisper's internal VAD (`vad_filter=False`) — redundant with Silero
   - Increased ASR minimum segment duration (0.5s→1.0s)
   - **Result:** 8/12 transcriptions excellent on physical phone

4. **Physical Phone Testing Results:**
   - Hindi/Hinglish: "सुनिए, यह wrong turn है, इस तरह से मत करिये." — excellent
   - Long Hinglish: "आपको समझ नहीं आ रहा...otherwise I'll raise a complaint." — excellent
   - Code-mixed: "Stop stop, nahi nahi nahi, aise nahi..." — excellent
   - Classifier correctly detected kidnapping scenario
   - Background music falsely transcribed as English lyrics (remaining issue)

**Key Findings:**
- Whisper auto-detect is USELESS on <3s Hindi audio — always guesses wrong language
- DeepFilterNet3 hurts more than helps when resampling low-quality phone audio
- Longer segments (3-10s) = dramatically better accuracy than short (1-2s)
- Forcing language="hi" still correctly handles English words in code-mixed speech

**Files Created:** None
**Files Modified:** 9 (see Current Session Status above)

---

### Session 14: February 23, 2026 — Tier 3: Mobile Hardening

**Duration:** Full session

**Objective:** Complete mobile hardening — Riverpod state management, new screens, error handling, scaffolding cleanup.

**Completed (8 steps):**

1. **Dependencies**: Added `flutter_riverpod ^2.6.1` (kept all existing deps for future use)
2. **Scaffolding cleanup**: Deleted 14 empty directories + 2 `.gitkeep` files
3. **Riverpod providers (5 files)**:
   - `providers/service_providers.dart` — wraps existing singletons (ApiService, WebSocketService, AudioService)
   - `providers/auth_provider.dart` — AuthNotifier with SharedPreferences persistence, dev-mode auth
   - `providers/ride_provider.dart` — RideNotifier managing full ride lifecycle, transcripts, threats, GPS-enabled SOS
   - `providers/websocket_provider.dart` — StreamProviders for WS connection and messages
   - `providers/audio_provider.dart` — AudioNotifier for mic permission and recording state
4. **Refactored existing screens**: HomeScreen + RideScreen → `ConsumerStatefulWidget`, all `setState` replaced with Riverpod `ref.read/watch`
5. **4 new screens**:
   - `LoginScreen` — dev-mode auth form (name + ID → SharedPreferences → Bearer token)
   - `EnrollmentScreen` — 5-second voice recording → base64 → speaker enrollment API
   - `SettingsScreen` — user info, voice enrollment, server config, logout
   - `AlertScreen` — full-screen red alert with 10s countdown, auto-escalation, GPS location on SOS
6. **Navigation + auth guard**: `main.dart` watches authProvider, routes to Login or Home
7. **Error handling**:
   - WebSocket: exponential backoff (1s→2s→4s→8s→16s→30s cap, unlimited retries)
   - RideScreen: connection status banner ("Connection lost, reconnecting...")
   - ApiService: parses backend `detail` field into readable error messages
8. **Test + cleanup**: Widget test updated for ProviderScope + LoginScreen, `dart format` clean, `flutter analyze` → 0 issues

**File counts:** 9 → 19 Dart files. 14 empty dirs deleted. 10 new files, 8 modified.

**Files Created:**
| File | Purpose |
|------|---------|
| `lib/providers/service_providers.dart` | Expose singletons as Riverpod providers |
| `lib/providers/auth_provider.dart` | Auth state (login/logout/persist) |
| `lib/providers/ride_provider.dart` | Ride lifecycle + transcripts + threats + SOS |
| `lib/providers/websocket_provider.dart` | WS connection state + message streams |
| `lib/providers/audio_provider.dart` | Mic permission + recording state |
| `lib/presentation/screens/auth/login_screen.dart` | Dev-mode login form |
| `lib/presentation/screens/enrollment/enrollment_screen.dart` | Voice enrollment |
| `lib/presentation/screens/settings/settings_screen.dart` | Settings + logout |
| `lib/presentation/screens/alert/alert_screen.dart` | Full-screen alert with countdown |
| `lib/presentation/widgets/transcript_item.dart` | Extracted from ride_screen.dart |

**Files Modified:**
| File | Change |
|------|--------|
| `pubspec.yaml` | Added flutter_riverpod |
| `lib/main.dart` | ProviderScope, ConsumerWidget, auth guard |
| `lib/presentation/screens/home/home_screen.dart` | ConsumerStatefulWidget + Riverpod |
| `lib/presentation/screens/ride/ride_screen.dart` | ConsumerStatefulWidget + Riverpod + banners |
| `lib/services/websocket_service.dart` | Exponential backoff, unlimited retries |
| `lib/services/api_service.dart` | Error message parsing |
| `lib/data/models/ride_model.dart` | Fixed dangling doc comment |
| `test/widget_test.dart` | ProviderScope + LoginScreen test |

---

### Session 13: February 23, 2026 — Manual Testing + Documentation

**Duration:** Short session

**Objective:** Manually test threat classifier with custom inputs, document findings, plan optimization

**Completed:**

1. **Interactive Test Script** (`backend/test_classifier.py`):
   - Created interactive CLI tool for manual classifier testing
   - Type any Hindi/English/Hinglish sentence, see classification results with probabilities
   - Includes optional batch mode with 27 preset test cases

2. **Manual Testing Findings:**
   - Confirmed overfitting on synthetic categories: novel phrasings like "ye konsa rasta hai?" (benign route question) incorrectly classified as kidnapping
   - Model memorizes synthetic templates rather than learning generalizable threat patterns
   - Performs well on sentences similar to training data, poorly on novel expressions
   - FP rate on safe text confirmed at ~28%

3. **Documentation Updates:**
   - Updated ARCHITECTURE.md Section 5.4: expanded Known Limitations with manual testing evidence
   - Updated IMPLEMENTATION-PLAN.md Section 13.1.4: added 8 classifier optimization tasks (P11-014 through P11-021) with acceptance criteria
   - Updated ProjectProgress.md: session log, revised Areas Needing Improvement

4. **Decision: Model stable for MVP, optimization deferred to Phase 11**
   - Current model works for obvious threats (direct Hindi/English threat phrases)
   - Two-tier system (keyword Tier 1 + transformer Tier 2) provides safety net
   - Phase 11 will address: real data sourcing, threshold tuning, data augmentation, retraining

**Files Created:** `backend/test_classifier.py`
**Files Modified:** `ProjectProgress.md`, `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION-PLAN.md`

---

### Session 12: February 22-23, 2026 — Tier 2: Classifier Fine-Tuning

**Duration:** Extended session (~6 hours across 2 context windows)

**Objective:** Fine-tune a threat classifier to replace the untrained HingBERT stub

**Completed:**

1. **Training Infrastructure** (`backend/training/`):
   - Built complete training pipeline: config, losses, data preparation, synthetic generation, training, evaluation, export
   - Implemented Asymmetric Loss (ASL) with class-weighted variant using Effective Number of Samples
   - Created 5,000 synthetic Hindi/Hinglish threat samples across 6 categories
   - Downloaded and merged 5 real datasets (~15K samples): HASOC, TRAC-1, Hindi Abusive, Jigsaw, HateXplain
   - Label mapping from 5 different source schemas to unified 6-category system

2. **5-Model Cross-Validation**:
   - Attempted 5 models: MuRIL, HingRoBERTa-Mixed, XLM-RoBERTa, mDeBERTa v3, IndicBERT v2
   - 3 models failed due to PyTorch CVE-2025-32434 (blocks .bin format loading in torch 2.5.1)
   - HingRoBERTa completed full 5-fold CV: F1-macro = 0.916 ± 0.002
   - XLM-RoBERTa partial (fold 5 serialization error)
   - HingRoBERTa selected as winner

3. **Final Model Training**:
   - Retrained HingRoBERTa on full dataset (19,735 samples)
   - Fixed data split issue: synthetic data split 80/20 into train/val for proper evaluation
   - Killed zombie training process from previous context window (17x GPU slowdown)
   - Fixed dropout Sequential wrapper bug (corrupted weight key names during save)
   - Best checkpoint at epoch 7 (F1-macro=0.929), ran full 10 epochs

4. **Evaluation & Export**:
   - Combined test set: F1-macro=0.932, Precision=0.915, Recall=0.951
   - Real-only test set: F1-macro=0.370 (only 3/6 categories have real test data)
   - Per-category threshold optimization saved to optimal_thresholds.json
   - Model exported to `backend/models/threat_classifier/` (1.1GB)

5. **Runtime Integration**:
   - Updated `classifier.py`: sigmoid activation, per-category thresholds, local model loading
   - Added `classifier_model_path` to `config.py`
   - Integration test: 7/7 test cases passed, 10-15ms inference time
   - Two-tier system preserved: keyword Tier 1 + fine-tuned transformer Tier 2

**Key Bugs Fixed:**
- Real val set missing 3/6 categories → synthetic 80/20 split
- Zombie GPU process from previous context → `taskkill //PID`
- Dropout wrapper changing weight key names → unwrap before save + remap existing weights
- Memory-mapped safetensors can't overwrite → save-delete-rename pattern

**Files Created:** 10 training pipeline files + 1 model directory (9 files)
**Files Modified:** 2 (`classifier.py`, `config.py`)

**Key Learning:** When wrapping a classification head in `nn.Sequential(Dropout, head)`, the state dict keys change from `classifier.X` to `classifier.1.X`. This causes `from_pretrained()` to silently load random weights instead of trained weights — catastrophic for inference.

---

### Session 11: February 22, 2026 — Tier 1 Fixes

**Duration:** Single session

**Objective:** Fix 5 critical backend gaps (Tier 1) that block production readiness

**All 5 Fixes Completed:**

1. **Whisper → Thread Pool** (`src/models/asr.py`) ✅
   - Extracted synchronous `self._model.transcribe()` into `_transcribe_sync()`
   - Wrapped call in `await asyncio.to_thread(self._transcribe_sync, audio, language)`
   - Event loop now free during 0.5-5s Whisper inference

2. **Pipeline → DB Persistence** (`src/api/websocket.py`) ✅
   - Added `_persist_transcript()` async helper — writes TranscriptLog records
   - Added `_persist_threat()` async helper — writes ThreatLog records
   - Both use `async_session_factory` (work outside request context)
   - Both have try/except so DB failures don't break WebSocket streaming
   - Called via `asyncio.create_task()` alongside existing WebSocket broadcasts

3. **RVFM Enrollment Bridge** (`src/api/websocket.py`) ✅
   - Added `_load_ride_speakers()` — queries Ride → Speaker FKs, converts binary embeddings, calls `pipeline.register_speaker()`
   - Added `_bytes_to_embedding()` — struct.unpack binary → list[float]
   - In `websocket_audio_endpoint()`: loads speakers after connect, clears on disconnect
   - Uses existing `pipeline.register_speaker()` and `pipeline.clear_speakers()` (already implemented in orchestrator)

4. **JWT Auth Validation** (`src/api/deps.py`, `src/core/config.py`) ✅
   - Added `jwt_secret`, `jwt_algorithm`, `jwt_expiry_seconds` to Settings
   - Implemented `jwt.decode()` with PyJWT in `get_current_user_id()`
   - Dev mode: tries JWT first, falls back to raw token (backwards compat)
   - Production mode: strict JWT validation with proper error handling (expired, invalid)
   - Updated WebSocket `_authenticate_websocket()` to use JWT too

5. **Alembic Migrations** (`backend/alembic/`) ✅
   - Initialized Alembic with async SQLAlchemy support
   - Configured `env.py` with `async_engine_from_config` + `render_as_batch=True` (SQLite compat)
   - Auto-generated initial migration — detected all 6 tables + all indexes
   - Deleted old `saferide.db`, ran `alembic upgrade head` — fresh DB created
   - Verified: 7 tables (6 app + `alembic_version`)

**Tests:** All 36 existing tests pass (0 regressions)

**Dependencies Added:** `PyJWT>=2.8.0` (installed), `alembic>=1.13.0` (was already installed)

**Files Modified:**
- `backend/src/models/asr.py` — Thread pool for Whisper
- `backend/src/api/websocket.py` — DB persistence + RVFM bridge + JWT WebSocket auth
- `backend/src/core/config.py` — JWT settings
- `backend/src/api/deps.py` — JWT validation
- `backend/requirements.txt` — PyJWT, alembic
- `backend/.env.example` — JWT vars
- `backend/src/db/base.py` — Alembic awareness comment

**Files Created:**
- `backend/alembic.ini` — Alembic configuration
- `backend/alembic/env.py` — Async migration environment
- `backend/alembic/script.py.mako` — Migration template
- `backend/alembic/versions/402037715364_initial_schema.py` — Initial migration
- `backend/alembic/README` — Alembic readme

---

### Session 10: February 10, 2026 — Reality Audit

**Duration:** Extended session

**Objective:** Full codebase audit, honest status assessment, recalibrate development plan

**Completed:**

1. **Full Codebase Analysis:**
   - Read and analyzed all 32 backend Python files across 6 layers (API, Core, DB, Models, Pipeline, Services)
   - Read and analyzed all 9 mobile Dart files + pubspec.yaml
   - Read all 4 documentation files (ARCHITECTURE.md, IMPLEMENTATION-PLAN.md, API-TESTING-GUIDE.md, CONTRIBUTING.md)
   - Read complete ProjectProgress.md (1172 lines)

2. **Critical Gaps Identified:**
   - **Pipeline → DB persistence gap**: on_transcript/on_threat callbacks never write to TranscriptLog/ThreatLog
   - **RVFM enrollment bridge missing**: Speaker embeddings stored in DB but never loaded into pipeline stage
   - **HingBERT untrained**: Random weights, keyword tier only. Workaround masks the issue.
   - **Whisper blocks event loop**: Synchronous model.transcribe() freezes backend 0.5-5s
   - **JWT auth is dev stub**: Any token accepted, production mode raises "not implemented"
   - **Mobile prototype-grade**: 13/21 unused pubspec deps, 9+ empty dirs, raw setState everywhere

3. **Progress Recalibration:**
   - Previous claimed completion: ~65%
   - Honest assessment: ~45% of production-ready MVP
   - Key insight: "demo works on happy path" ≠ "system is reliable for safety-critical use"

4. **Development Plan Restructured:**
   - Replaced linear phase ordering with reality-based 5-tier priority system
   - Tier 1: Fix broken backend bridges (persistence, RVFM, thread pool, auth, migrations)
   - Tier 2: HingBERT fine-tuning (ML project within the project)
   - Tier 3: Mobile hardening (cleanup, state management, missing screens)
   - Tier 4: Alert system + testing
   - Tier 5: Deferred (on-device ML, optimization, deployment)

5. **Documentation Updated:**
   - ProjectProgress.md: Honest status table, Session 10 notes, tiered priority system
   - IMPLEMENTATION-PLAN.md: Updated milestone/phase statuses, added reality-based priority section
   - ARCHITECTURE.md: Updated development phases section, document history

**Key Finding:** The backend architecture is genuinely good (B+). The pipeline POC works. But 3 of 5 ML stages don't do what they claim, and the mobile app is a thin prototype with massive unused dependency bloat. The hardest remaining work is ahead, not behind.

**Files Modified:**
- `ProjectProgress.md` — Honest status, Session 10, tiered priorities
- `docs/IMPLEMENTATION-PLAN.md` — Updated phase statuses, reality-based priority section
- `docs/ARCHITECTURE.md` — Updated development phases, document history

---

### Session 9: February 6, 2026

**Duration:** Extended session

**Objective:** Fix VAD duration bug, establish reliable physical phone testing workflow

**Completed:**

1. **VAD Duration Bug Fix (`stages.py`):**
   - Whisper's synchronous `model.transcribe()` blocks the event loop for 0.5-5s
   - This compressed wall-clock timestamps of subsequent VAD chunks, producing `duration=0.00s`
   - Fixed by using sample-count-based duration: `len(audio) / sample_rate` instead of timestamp deltas
   - Root cause: CPU-bound Whisper inference starves async tasks of event loop time

2. **Network Discovery (Airtel Router WiFi Band Isolation):**
   - Devices on different WiFi bands (2.4GHz vs 5GHz) cannot see each other
   - Even with AP isolation disabled, Airtel router isolates bands
   - Direct WiFi connection between phone and laptop unreliable

3. **ADB Reverse Port Forwarding Setup:**
   - Solution: `E:\Android_SDK\platform-tools\adb.exe reverse tcp:8000 tcp:8000`
   - Maps phone's `127.0.0.1:8000` through USB to laptop's `localhost:8000`
   - Mobile app uses `127.0.0.1` in `app_config.dart` — works via USB tunnel
   - Persists per USB connection (re-run only when unplugging/replugging)

4. **First Successful Physical Device E2E Test:**
   - Device: Xiaomi 21091116AI
   - Audio streaming continuous (no emulator ~5s dropout)
   - Threat detection working with keyword classifier
   - Transcripts appearing in mobile UI in real-time
   - SOS and "I'm Safe" buttons functioning correctly

**Files Modified:**
- `backend/src/pipeline/stages.py` - Sample-count duration fix
- `mobile/lib/core/config/app_config.dart` - URLs to 127.0.0.1:8000 for ADB reverse

---

### Session 8: February 6, 2026

**Duration:** Extended session

**Objective:** Fix mobile-backend integration bugs for end-to-end pipeline

**Completed:**

1. **WebSocket StreamController Lifecycle Fix (`websocket_service.dart`):**
   - Bug: Controllers were recreated on each `connect()`, but `initState()` subscriptions held references to old dead streams
   - Fix: Made controllers persistent `final` fields that survive connect/disconnect cycles

2. **WebSocket Message Type Mapping (`websocket_service.dart`):**
   - Bug: Backend sends `"threat_alert"` but Flutter enum expected `"threat"`
   - Fix: Added `_typeMap` dictionary to map backend message types to enum values
   - Also mapped: `speaker_identified`, `connection_status`, `streaming_status`, `pong`

3. **Ride Screen Field Mismatches (`ride_screen.dart`):**
   - Bug: Backend sends `speaker_role`/`transcript`, Flutter was reading `speaker`/`text`
   - Fix: Updated field access to match backend's actual JSON keys

4. **Classifier Always-Critical Fix (`classifier.py`):**
   - Bug: Untrained HingBERT model (random weights) always produced ~0.83 threat score → CRITICAL
   - Fix: If no keyword categories detected, default to SAFE level regardless of BERT score
   - Keyword detection still works correctly for actual threat phrases

5. **"I'm Safe" Button 404 Fix (`ride_screen.dart`):**
   - Bug: Pipeline-detected threats don't create DB alert records, so cancel API returned 404
   - Fix: Dismiss locally for pipeline threats (just close dialog), only call cancel API for SOS alerts

6. **SOS 400 on Second Press Fix (`ride_screen.dart`):**
   - Bug: Second SOS press hit 400 because ride already in ALERT status
   - Fix: Handle `DioException` 400 gracefully (show feedback instead of crash)

7. **Backend Logging Improvements (`websocket.py`):**
   - Added `[TRANSCRIPT]` and `[THREAT]` log prefixes for pipeline results
   - Makes it easy to grep for transcription and threat events in logs

8. **Switched to Physical Phone:**
   - Changed `app_config.dart` URLs from `10.0.2.2` (emulator) to `192.168.1.2` (WiFi IP)
   - Later changed to `127.0.0.1` for ADB reverse (Session 9)

**Files Modified:**
- `mobile/lib/services/websocket_service.dart` - Persistent controllers, type mapping
- `mobile/lib/presentation/screens/ride/ride_screen.dart` - Field names, safe dismiss, SOS handling
- `backend/src/models/classifier.py` - Default to SAFE when no keywords detected
- `backend/src/api/websocket.py` - Transcript/threat logging
- `mobile/lib/core/config/app_config.dart` - Physical phone IP

---

### Session 7: February 6, 2026

**Duration:** Medium session

**Objective:** Debug emulator audio pipeline, prove full pipeline works

**Completed:**

1. **Emulator Microphone Investigation:**
   - Discovered emulator DOES capture real audio initially (~5s)
   - Audio quality: RMS=5908, MAX=15610, VAD confidence=1.000
   - After ~5-6 seconds, audio drops to absolute zero (RMS=0.0, MAX=0) permanently
   - Saved `debug_emulator_audio.wav` at `backend/` for playback verification
   - Conclusion: Emulator limitation, NOT a code bug

2. **Full Pipeline Proven on Initial Audio:**
   - All stages executed successfully on the ~5s of real audio:
   - NoiseReduction → VAD → ASR → RVFM → Aggregator → Classifier → WebSocket output
   - Transcriptions generated, speaker embeddings extracted, threat classification ran
   - Results delivered back through WebSocket to the mobile app

**Key Finding:** The entire backend pipeline works correctly. The emulator mic limitation is the only blocker — physical device testing is required.

**Files Created:**
- `backend/debug_emulator_audio.wav` - Captured emulator audio for verification

---

### Session 6: February 6, 2026

**Duration:** Extended session

**Objective:** Fix accumulated bugs across backend and mobile

**Completed:**

1. **Backend `rides.py:310` Pagination Bug:**
   - Bug: Used `len(results)` for total count instead of proper `COUNT(*)` query
   - Fix: Added separate count query for accurate pagination totals

2. **Backend `alerts.py:194` Categories Corruption:**
   - Bug: Alert categories being stored incorrectly
   - Fix: Store categories in `trigger_reason` field instead

3. **Backend `orchestrator.py:373` Output Processor Bug:**
   - Bug: Output processor was reading from the wrong queue
   - Fix: Changed to read from `_output_queue`

4. **Backend `orchestrator.py` Missing ride_id:**
   - Bug: Pipeline results didn't include ride_id, making it impossible to route results
   - Fix: Added ride_id fields to pipeline result types

5. **Mobile `widget_test.dart` Broken:**
   - Bug: Test referenced old widget structure
   - Fix: Updated to match actual HomeScreen implementation

6. **Mobile `home_screen.dart` Hardcoded TEST123:**
   - Bug: Ride ID hardcoded as "TEST123" for debugging
   - Fix: Added vehicle info dialog that prompts for license plate

7. **Mobile `ride_screen.dart` Stacking Alert Dialogs:**
   - Bug: Multiple threat alerts stacked dialogs on top of each other
   - Fix: Added guard flag to prevent showing dialog while one is already open

**Files Modified:**
- `backend/src/api/rides.py` - Pagination count fix
- `backend/src/api/alerts.py` - Categories storage fix
- `backend/src/pipeline/orchestrator.py` - Output queue + ride_id fixes
- `mobile/test/widget_test.dart` - Updated to match HomeScreen
- `mobile/lib/presentation/screens/home/home_screen.dart` - Vehicle info dialog
- `mobile/lib/presentation/screens/ride/ride_screen.dart` - Dialog stacking guard

---

### Session 5: February 5, 2026

**Duration:** Extended session

**Objective:** Set up Flutter development environment and test end-to-end audio pipeline

**Completed:**

1. **Flutter SDK Installation:**
   - Installed Flutter SDK v3.38.9
   - Configured Android SDK at `E:\Android_SDK`
   - Installed Android command-line tools
   - Accepted Android licenses

2. **Mobile App Bug Fixes:**
   - **pubspec.yaml:**
     - Upgraded `record` package from ^5.0.4 to ^6.0.0 (fixed Linux compatibility)
     - Upgraded `flutter_local_notifications` from ^16.3.0 to ^18.0.0 (fixed bigLargeIcon ambiguity)
     - Commented out missing asset/font references

   - **app_theme.dart:**
     - Changed `CardTheme()` to `CardThemeData()` (Flutter 3.38.9 API change)

   - **build.gradle.kts (Android):**
     - Added core library desugaring for Java 8+ APIs
     - Set minSdk to 21, targetSdk to 35
     - Added multiDex support
     - Added desugaring dependency

   - **AndroidManifest.xml:**
     - Added INTERNET, RECORD_AUDIO, ACCESS_FINE_LOCATION, ACCESS_COARSE_LOCATION
     - Added FOREGROUND_SERVICE, VIBRATE permissions

   - **websocket_service.dart:**
     - Fixed message format: changed to `audio_chunk` type with `audio_base64` field

   - **audio_service.dart:**
     - Added debug logging for audio chunks

3. **Backend Fixes:**
   - **vad.py (Silero VAD):**
     - Fixed chunk size requirement (512 samples at 16kHz, not 1024)
     - Added padding for short audio chunks
     - Process in correct 512-sample chunks

   - **.env:**
     - Added `ENABLE_PIPELINE_ON_STARTUP=true`
     - Changed `LOG_LEVEL=DEBUG` for diagnostics

   - **stages.py:**
     - Added debug logging to VAD stage for speech detection tracking

4. **CUDA/PyTorch Setup:**
   - Reinstalled PyTorch with CUDA 12.1 support
   - Verified GPU detection: "CUDA available: True, GPU: NVIDIA GeForce RTX 4070 Laptop GPU"

5. **Testing Infrastructure:**
   - Created `test_audio_websocket.py` - Direct pipeline test script
   - Bypasses mobile app to test WebSocket + audio pipeline directly
   - Generates speech-like audio with formant synthesis
   - Supports real audio file input

6. **Deployment Testing:**
   - Successfully deployed app to Android emulator (API 36)
   - WebSocket connection established
   - Backend ML pipeline initialized with all models loaded
   - Identified emulator microphone as blocking issue

**Files Modified:**
- `mobile/pubspec.yaml` - Package upgrades
- `mobile/lib/core/theme/app_theme.dart` - CardThemeData fix
- `mobile/android/app/build.gradle.kts` - Desugaring, SDK versions
- `mobile/android/app/src/main/AndroidManifest.xml` - Permissions
- `mobile/lib/services/websocket_service.dart` - Message format
- `mobile/lib/services/audio_service.dart` - Debug logging
- `backend/src/models/vad.py` - Chunk size fix
- `backend/src/pipeline/stages.py` - VAD debug logging
- `backend/.env` - Pipeline startup, debug logging

**Files Created:**
- `backend/test_audio_websocket.py` - Pipeline test script

**Current Blocker:**
- Android emulator's virtual microphone not producing audio data
- Recording starts but `_onAudioData` callback never fires
- Options: Configure emulator mic passthrough OR use physical device

**Next Steps:**
1. Either configure emulator microphone in Extended Controls
2. Or test with physical Android device (more reliable)
3. Complete end-to-end test with real speech audio
4. Verify VAD → ASR → Classifier pipeline produces results

---

### Session 4: February 2, 2026

**Duration:** Extended session

**Objective:** Complete mobile app foundation and test APIs

**Completed:**

1. **Backend Bug Fixes**:
   - Fixed `APIError` import missing from `core/__init__.py`
   - Installed missing `aiosqlite` dependency for async SQLite
   - Fixed async database session bug in `deps.py` (was using async generator instead of context manager)
   - All APIs now working correctly

2. **Documentation**:
   - Created comprehensive `docs/API-TESTING-GUIDE.md` with examples for all endpoints
   - Added Database Schema section (7.4) to `docs/ARCHITECTURE.md`
   - Full ER diagram and table descriptions

3. **API Testing**:
   - Tested all major endpoints via Swagger UI
   - Verified ride creation, speaker enrollment, alerts working
   - Confirmed database persistence with SQLite

4. **Phase 5: Mobile App Foundation (75% Complete)**:
   - Created `core/config/app_config.dart` - API URLs, audio settings
   - Created `core/theme/app_theme.dart` - App colors, threat level colors
   - Created `data/models/ride_model.dart` - Ride, Alert, Vehicle models
   - Created `services/api_service.dart` - REST API client with Dio
   - Created `services/websocket_service.dart` - Real-time WebSocket streaming
   - Created `services/audio_service.dart` - Microphone capture with record package
   - Created `presentation/screens/home/home_screen.dart` - Main screen with start ride
   - Created `presentation/screens/ride/ride_screen.dart` - Active monitoring with SOS
   - Updated `main.dart` - App entry point with theme support

5. **Blocker Identified**:
   - Flutter SDK not installed on system
   - Documented full installation steps in this file

**Files Created:** 9 new mobile files

**Status:** Mobile code complete, awaiting Flutter SDK installation

---

### Session 3: February 2, 2026

**Duration:** Short session

**Completed:**
1. **Test Execution & Fixes**:
   - Ran backend tests (`pytest tests/ -v`)
   - Fixed test isolation issue in `test_core.py`
   - Tests were picking up `.env` file values instead of defaults
   - Added `_env_file=None` to Settings() calls in tests
   - All 36 tests now passing

2. **Documentation Sync**:
   - Updated ProjectProgress.md with current status
   - Updated IMPLEMENTATION-PLAN.md with completion markers
   - Marked all backend phases (0-4) as complete

**Status:** Backend ready for API testing via Swagger UI

**Next Step:** Start server with `python -m src.main` and test at http://localhost:8000/docs

---

### Session 2: February 2026

**Duration:** Extended session

**Completed:**
1. **Noise Reduction Module (P2-003)**:
   - RNNoiseONNX wrapper for ONNX-based noise reduction
   - SpectralNoiseReduction using noisereduce library
   - AdaptiveNoiseReduction with custom hybrid approach
   - Factory function with auto-selection
   - NoiseReductionStage for pipeline integration
   - Updated orchestrator with noise reduction support

2. **Complete Phase 4: API & WebSocket**:
   - Created API dependencies module (`api/deps.py`)
   - Created comprehensive schemas (`api/schemas.py`)
   - Implemented Rides CRUD endpoints (`api/rides.py`)
   - Implemented Speakers/Enrollment endpoints (`api/speakers.py`)
   - Implemented Alerts endpoints (`api/alerts.py`)
   - Implemented WebSocket streaming (`api/websocket.py`)
   - Updated main.py with router registration
   - Integrated pipeline with WebSocket callbacks
   - Updated health check endpoint

**Files Created/Modified:** 10+

**Lines of Code Added:** ~1800+

### Session 1: February 2026

**Duration:** Extended session

**Completed:**
1. Full project structure setup
2. Complete Phase 0 (Setup & Infrastructure)
3. Complete Phase 1 (Backend Core)
4. Complete Phase 2 (ML Pipeline) - excluding noise reduction
5. Complete Phase 3 (RVFM)

**Files Created:** 35+

**Lines of Code:** ~4500+

---

## Notes for Ashu

### ✅ MILESTONE: Hindi/Hinglish STT Working on Physical Device

Full pipeline tested with real Hindi/Hinglish speech on Xiaomi 21091116AI. Whisper large-v3-turbo with forced Hindi produces excellent transcriptions (8/12 segments). Threat classifier correctly detects threats including kidnapping scenarios. Remaining issue: background music triggers false speech detection.

**Current focus:** Tier 1 ✅, Tier 2 ✅, Tier 3 ✅, STT ✅. Next: Tier 4 (alert system + testing), music rejection fix, classifier FP improvement.

### Quick Start (Resume Development)

**Step 0 - Connect Phone:**
- Connect Xiaomi via USB with USB debugging enabled
- On MIUI: also enable "USB debugging (Security settings)" and watch for install popups

**Step 1 - ADB Reverse (run once per USB connection):**
```bash
E:\Android_SDK\platform-tools\adb.exe reverse tcp:8000 tcp:8000
```

**Terminal 1 - Backend:**
```bash
cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
conda activate saferide
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```
Wait for: "ML pipeline initialized and started"

**Terminal 2 - Flutter App on Physical Device:**
```bash
cd E:\ML_WORK\ML_WORK\SafeRide-V2\mobile
flutter run
```

**Alternative: Test Pipeline Directly (no phone needed):**
```bash
cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
python test_audio_websocket.py
```

### Environment Details

| Component | Value |
|-----------|-------|
| Flutter Version | 3.38.9 |
| Dart Version | 3.8.3 |
| Android SDK | E:\Android_SDK |
| Python Env | conda activate saferide |
| GPU | NVIDIA RTX 4070 Laptop GPU |
| CUDA | 12.1 (via PyTorch) |
| Backend URL | http://localhost:8000 |
| WebSocket URL | ws://localhost:8000/ws/audio/{ride_id} |

### Key Files Modified in Sessions 6-9

| File | Change | Session |
|------|--------|---------|
| `backend/src/api/rides.py` | Pagination count fix | 6 |
| `backend/src/api/alerts.py` | Categories storage fix | 6 |
| `backend/src/pipeline/orchestrator.py` | Output queue + ride_id fixes | 6 |
| `backend/src/models/classifier.py` | Default SAFE when no keywords | 8 |
| `backend/src/api/websocket.py` | Transcript/threat logging | 8 |
| `backend/src/pipeline/stages.py` | Sample-count VAD duration fix | 9 |
| `mobile/lib/services/websocket_service.dart` | Persistent controllers, type mapping | 8 |
| `mobile/lib/presentation/screens/ride/ride_screen.dart` | Field names, safe dismiss, SOS, dialog guard | 6, 8 |
| `mobile/lib/presentation/screens/home/home_screen.dart` | Vehicle info dialog | 6 |
| `mobile/lib/core/config/app_config.dart` | URLs → 127.0.0.1 for ADB reverse | 8, 9 |
| `mobile/test/widget_test.dart` | Match actual HomeScreen | 6 |

### Mobile App Features Implemented

| Feature | Screen | Status |
|---------|--------|--------|
| Start New Ride | Home Screen | ✅ Ready |
| View Active Ride | Home Screen | ✅ Ready |
| Recent Rides List | Home Screen | ✅ Ready |
| Threat Level Indicator | Ride Screen | ✅ Ready |
| Real-time Transcripts | Ride Screen | ✅ Ready |
| SOS Button | Ride Screen | ✅ Ready |
| Pause/Resume Monitoring | Ride Screen | ✅ Ready |
| End Ride | Ride Screen | ✅ Ready |
| WebSocket Connection | Background | ✅ Ready |
| Audio Streaming | Background | ✅ Ready |

### When Starting a New Session

1. **Check this file** for current status (see "Current Session Status" at top)
2. **Connect phone** via USB, enable USB debugging
3. **ADB reverse:** `E:\Android_SDK\platform-tools\adb.exe reverse tcp:8000 tcp:8000`
4. **Start backend:**
   ```bash
   cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
   conda activate saferide
   python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
   ```
5. **Run Flutter app on phone:**
   ```bash
   cd E:\ML_WORK\ML_WORK\SafeRide-V2\mobile
   flutter run
   ```

### Troubleshooting

| Issue | Solution |
|-------|----------|
| "Pipeline not running" in backend | Add `ENABLE_PIPELINE_ON_STARTUP=true` to .env |
| CUDA not available | `pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121` |
| VAD chunk size error | Already fixed in vad.py (512 samples) |
| VAD duration=0.00s | Already fixed in stages.py (sample-count duration) |
| Emulator audio dies after ~5s | Emulator limitation — use physical device instead |
| Phone can't reach backend over WiFi | Use ADB reverse: `adb reverse tcp:8000 tcp:8000` |
| `adb` not recognized | Use full path: `E:\Android_SDK\platform-tools\adb.exe` |
| ADB reverse stopped working | Re-run after unplugging/replugging USB |
| MIUI install fails silently | Enable "USB debugging (Security settings)" + watch phone for popup |
| WebSocket timeout | Ensure backend is running on port 8000 |
| Flutter build errors | Run `flutter clean && flutter pub get` |
| Classifier always shows CRITICAL | Fixed in Session 12 — HingRoBERTa fine-tuned, 6 categories working |
| Hindi transcription garbage | Fixed in Session 15 — Force `WHISPER_LANGUAGE=hi` in .env, disable NR |
| Background music triggers alerts | Known issue — Silero VAD can't distinguish music from speech. Needs energy/spectral filter. |
| Wrong backend (Django 404) | Another service on port 8000. Kill it, then start SafeRide backend. |

---

*This document is updated after each development session.*
*Last updated: February 25, 2026 - Session 17*
