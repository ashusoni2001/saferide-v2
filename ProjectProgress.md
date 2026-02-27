# SafeRide V2 - Project Progress Tracker

> **Last Updated:** February 27, 2026 (Session 25 — All Development Complete, Entering Testing Phase)
> **Current Phase:** Phase 0 ✅ → Phase 1 ✅ → Phase 2 ✅ → Phase 3 ✅ → Phase 4 ✅ → Phase 5 ✅ → Phase 6 ✅ → Phase 7 ✅ → Phase 8 ✅ → Phase 9 ✅ → Phase 10 🔄 → Phase 11 🔄
> **Status:** All core features complete. **299 tests (216 backend + 83 mobile).** Production auth (Google Sign-In + JWT), sherpa-onnx on-device ASR, hybrid transcript path, MusicFilterStage, RVFM fully wired, Llama 3.2 3B classifier — all implemented. **Entering structured manual testing phase.**
> **Feature Completion:** ~95% of MVP features built
> **Production Readiness:** ~55-60% — all features implemented, needs device testing + cloud infrastructure + Play Store prep

---

## Quick Status Overview

| Phase | After S22 | After S25 (Current) | Key Change |
|-------|-----------|---------------------|------------|
| Phase 0: Project Setup | 100% | **100%** | — |
| Phase 1: Backend Core | 99% | **99%** | Redis configured but unused |
| Phase 2: ML Pipeline | 95% | **99%** | ✅ MusicFilterStage (S24), RVFM fully wired (S23) |
| Phase 3: RVFM | 70% | **95%** | ✅ **RVFM end-to-end wired (S23)**: enrollment→ride→matching→display. 32 new tests. |
| Phase 4: API/WebSocket | 99% | **99%** | ✅ Auth endpoints added (S25): /auth/google, /auth/refresh, /auth/me, /auth/logout |
| Phase 5: Mobile Foundation | 95% | **99%** | ✅ **End Ride fixed (S22).** Google Sign-In (S25). Secure storage. |
| Phase 6: Mobile UI | 70% | **90%** | ✅ End Ride working. Google profile card. Enrollment saves to auth. Speaker roles in transcripts. |
| Phase 7: On-Device ML | 40% | **90%** | ✅ **sherpa-onnx (S22)**: Whisper tiny int8 + Silero VAD replaces Vosk. Hybrid transcript path (S22). |
| Phase 8: Integration | 75% | **90%** | ✅ Hybrid path (S22). RVFM live matching (S23). Music filter (S24). Auth wired E2E (S25). |
| Phase 9: Alert System | 85% | **85%** | Notification + auto-escalation + emergency contacts. Needs device test. |
| Phase 10: Testing | 80% | **85%** | 299 tests (216 backend + 83 mobile). **Comprehensive testing plan created.** |
| Phase 11: Optimization | 20% | **35%** | ✅ MusicFilterStage (S24). Hybrid path reduces server load (S22). |
| Phase 12: Deployment | 5% | **5%** | Production config validator ✅. .env.example ✅. Cloud deployment pending. |
| Phase 13: Manual Testing | 0% | **5%** | ✅ **Comprehensive 80+ test case plan created** (`docs/TESTING-PLAN.md`). Execution pending. |

---

## Current Status (Session 25 — All Development Complete)

### Where We Are
All core development is complete. The system has been built across 25 sessions over ~5 weeks. Every major feature has been implemented, and the 3 critical issues found during device testing (S22) have all been resolved:

| S22 Issue | Severity | Resolution | Session |
|-----------|----------|------------|---------|
| End Ride button does nothing | HIGH | ✅ **FIXED** — try-catch + 5s timeouts, Navigator.pop always executes | S22 |
| Music transcribed as speech | HIGH | ✅ **FIXED** — New MusicFilterStage with 4 spectral features (librosa), threshold=0.65 | S24 |
| RVFM always returns UNKNOWN | HIGH | ✅ **FIXED** — 11 bugs fixed, enrollment→ride→matching→display fully wired | S23 |
| Offline mode non-functional | HIGH | ✅ **FIXED** — sherpa-onnx (Whisper tiny + Silero VAD) replaces Vosk, hybrid path | S22 |
| Auth is dev stub | HIGH | ✅ **FIXED** — Google Sign-In + JWT, ALL dev bypasses removed, 61 auth tests | S25 |

### What's Been Built (Complete Feature Set)

| Component | Description | Tests |
|-----------|-------------|-------|
| **Backend ML Pipeline** | Audio→NR→VAD→MusicFilter→[ASR\|RVFM]→Aggregator→Classifier(Llama)→WS+DB | 216 |
| **Llama 3.2 3B Classifier** | Via Ollama, 12/12 correct on Hindi, 0 false positives, ~2.3s inference | — |
| **RVFM Speaker ID** | ECAPA-TDNN, enrollment→ride association→live matching→role display | 32 |
| **Google Sign-In + JWT Auth** | Google ID token verification, JWT access/refresh with rotation, secure storage | 61 |
| **Alert System** | Manual SOS, auto-escalation (30s), emergency contacts, notifications | 11 |
| **On-Device ASR** | sherpa-onnx Whisper tiny int8 + Silero VAD (~104MB download) | 25 |
| **Hybrid Transcript Path** | Mobile ASR → server via WS, server skips Whisper, saves ~300ms | — |
| **Music Filter** | 4 spectral features (flatness, MFCC delta, centroid CV, autocorrelation), ~15ms | 12 |
| **Offline Pipeline** | On-device ASR + keyword classifier + local notifications | 27 |
| **Mobile App** | 6 screens, Riverpod state, 23 Dart files, Google profile, speaker roles | 83 |

### Current Numbers

| Metric | Value |
|--------|-------|
| **Total Tests** | **299** (216 backend + 83 mobile) |
| **Backend Python Files** | ~35 |
| **Mobile Dart Files** | 23 |
| **API Endpoints** | 35+ REST + 2 WebSocket |
| **DB Models** | 7 (User, Ride, Speaker, Alert, TranscriptLog, ThreatLog, RefreshToken) |
| **Pipeline Stages** | 7 (NR, VAD, MusicFilter, ASR, RVFM, Aggregator, Classifier) |
| **ML Models** | 5 (Silero VAD, Whisper large-v3-turbo, ECAPA-TDNN, Llama 3.2 3B, HingRoBERTa) |
| **Feature Completion** | ~95% |
| **Production Readiness** | ~55-60% |

### What's Next: Manual Testing Phase
A comprehensive manual testing plan has been created at `docs/TESTING-PLAN.md` (80+ test cases, 6 layers). The plan tests components bottom-up:
- **Layer 0**: Environment setup (7 tests)
- **Layer 1**: Backend isolation via curl (33+ tests)
- **Layer 2**: Mobile isolation on device (20+ tests)
- **Layer 3**: End-to-end integration (7 tests)
- **Layer 4**: Real-world stress (11 tests: car noise, battery, memory)
- **Layer 5**: Regression checklist (10 critical tests)

### Remaining to Production

| Task | Estimate | Status |
|------|----------|--------|
| Manual testing + bug fixes | 1-2 weeks | 🔄 Starting |
| Cloud deployment (GPU instance) | 1 week | ⬜ Pending |
| HTTPS / WSS enforcement | 2-3 days | ⬜ Pending |
| Play Store prep (privacy policy, AAB, listing) | 1 week | ⬜ Pending |
| Twilio/FCM activation (needs API keys) | 1 day | ⬜ Pending |
| **Estimated total** | **3-5 weeks** | |

---

## Session 25: Google Sign-In + JWT Auth (Feb 27, 2026)

### Objective
Replace the dev-mode auth stub (any string = valid user ID) with production-grade Google Sign-In + JWT authentication. Remove ALL dev bypasses — no fallbacks, no shortcuts.

### Backend Changes (10 Steps)
1. **Dependencies**: Added `google-auth>=2.0.0` to requirements.txt
2. **Config**: Added `google_client_id`, `jwt_access_expiry_seconds` (3600), `jwt_refresh_expiry_days` (30)
3. **DB Models**: User +`google_id`, +`profile_picture_url`, nullable `password_hash`/`email`. NEW `RefreshToken` model (SHA-256 hash, rotation, revocation)
4. **Auth Router** (NEW `auth.py`): POST `/auth/google` (Google ID token → JWT), POST `/auth/refresh` (rotation), GET `/auth/me`, POST `/auth/logout` (revoke all)
5. **deps.py**: **ALL dev bypasses REMOVED**. JWT-only decode → validate → return user_id
6. **websocket.py**: **ALL dev bypasses REMOVED**. JWT-only auth, no test-user-id bypass
7. **main.py**: Auth router, security headers (X-Content-Type-Options, X-Frame-Options, Referrer-Policy), tightened CORS
8. **Alembic migration**: `5e11fc61d0c4_add_google_auth.py`
9. **Test conftest**: `make_test_jwt()` helper for generating real JWT tokens
10. **61 new auth tests**: JWT validation (7), JWT attacks (12: alg:none, wrong secret, SQL injection, 100KB token), Google auth (8), refresh (5), /me (3), logout (4), WS auth (8), ownership (6), rate limit (4)

### Mobile Changes (7 Steps)
1. **Dependencies**: `google_sign_in`, `flutter_secure_storage`
2. **app_config.dart**: `googleWebClientId`
3. **api_service.dart**: Complete rewrite — auth methods + Dio 401→refresh→retry interceptor
4. **auth_provider.dart**: Complete rewrite — `signInWithGoogle()`, startup token validation, secure storage
5. **login_screen.dart**: Rewrite — Google Sign-In button only, no dev-mode UI
6. **ride_provider.dart**: WS token changed from `userId` to `accessToken` (3 locations)
7. **settings_screen.dart**: Google profile avatar + email display

### Result
- 216/216 backend tests pass, 0 flutter analyze issues
- **Setup required**: Google Cloud Console → OAuth 2.0 Client ID → set `GOOGLE_CLIENT_ID` in .env

### Files Created (3)
| File | Purpose |
|------|---------|
| `backend/src/api/auth.py` | Google auth, refresh, me, logout endpoints |
| `backend/tests/test_auth_google.py` | 21 Google auth tests |
| `backend/alembic/versions/5e11fc61d0c4_add_google_auth.py` | Migration for google_id, RefreshToken |

### Files Modified (12)
| File | Change |
|------|--------|
| `backend/requirements.txt` | +google-auth |
| `backend/src/core/config.py` | +google_client_id, +jwt_access/refresh expiry, stricter production guards |
| `backend/src/db/models.py` | User +google_id/profile_picture_url, NEW RefreshToken model |
| `backend/src/api/deps.py` | ALL dev bypasses removed, JWT-only validation |
| `backend/src/api/websocket.py` | ALL dev bypasses removed, JWT-only WS auth |
| `backend/src/main.py` | +auth_router, +security headers, tightened CORS |
| `backend/tests/conftest.py` | +make_test_jwt() helper |
| `backend/tests/test_auth.py` | 22 tests (JWT validation + attacks + bypass eliminated) |
| `backend/tests/test_websocket_auth.py` | 18 tests (WS auth + ownership + rate limit) |
| `mobile/lib/services/api_service.dart` | Complete rewrite with auth + interceptor |
| `mobile/lib/providers/auth_provider.dart` | Complete rewrite with Google Sign-In |
| `mobile/lib/presentation/screens/auth/login_screen.dart` | Rewrite: Google button only |

---

## Session 24: Music vs Speech Discrimination (Feb 27, 2026)

### Objective
Fix the music-as-speech pollution issue found during device testing (S22). The old 2-feature heuristic (crest factor + ZCR, borderline VAD 0.4-0.7 only) failed on vocal music.

### Solution: New MusicFilterStage
- **Position**: Between VAD and ASR/RVFM in pipeline
- **Analyzes**: Full SPEECH_END segments (3-5s) using 4 spectral features from librosa
- **Features**: Spectral flatness (weight 0.35), MFCC delta variance (0.25), spectral centroid CV (0.20), RMS autocorrelation peak (0.20)
- **Safety**: Every edge case (short segments, silence, errors, disabled) passes through. Only high-confidence music (score > 0.65) rejected.
- **Config**: `ENABLE_MUSIC_FILTER=true/false`, `MUSIC_CONFIDENCE_THRESHOLD=0.65`
- **Latency**: ~15ms per segment (CPU-bound in `asyncio.to_thread()`)
- **Rollback**: `ENABLE_MUSIC_FILTER=false` → instant bypass

### Files Modified (5)
| File | Change |
|------|--------|
| `backend/src/core/config.py` | +enable_music_filter, +music_confidence_threshold |
| `backend/src/pipeline/stages.py` | +MusicFilterStage, removed old heuristic from VADStage |
| `backend/src/pipeline/orchestrator.py` | Wired MusicFilterStage between VAD and ASR/RVFM |
| `backend/src/pipeline/__init__.py` | Export MusicFilterStage |
| `backend/tests/test_classifier_fp.py` | 12 new tests replacing 2 old ones |

### Result
- 175/175 backend tests pass (at time of session — before S25 added more)

---

## Session 23: RVFM End-to-End Wiring (Feb 27, 2026)

### Objective
Fix RVFM always returning UNKNOWN during rides. The enrollment screen worked, but enrolled speakers were never matched during live pipeline processing. 11 bugs found and fixed across 18 files.

### 5 Phases of Fixes

**Phase 1 — Type/Model Fixes (4 bugs)**:
- `speaker_role` added to `ThreatAssessment` dataclass
- `embed_utterance` → `extract_embedding` crash fix in speaker_encoder.py
- `encode_batch` wrapped in `asyncio.to_thread()` to prevent event loop blocking
- Cosine similarity normalized to [0,1] range

**Phase 2 — Pipeline Fixes (6 bugs)**:
- RVFMStage stores `(embedding, role)` tuples instead of bare embeddings
- Orchestrator passes `SpeakerRole` enum through pipeline
- ClassificationStage propagates `speaker_role` to output
- `_persist_threat` uses `assessment.speaker_role`
- AggregatorStage orphaned speakers cleaned up after 2s timeout
- Shared ECAPA model between API enrollment and pipeline stage

**Phase 3 — API Additions**:
- `PUT /rides/{id}/speaker` — associate speaker with ride
- `GET /speakers/me/enrolled` — check enrollment status

**Phase 4 — Mobile Fixes (7 changes)**:
- `AuthState` persists `speakerId`/`isEnrolled` in SharedPreferences
- EnrollmentScreen reuses existing speaker profile + saves to auth
- `api_service.dart`: +`setRideSpeaker()`, +`getEnrolledPassenger()`
- `ride_provider.dart` calls `setRideSpeaker()` on startRide
- Speaker roles mapped to "You"/"Driver"/"Unknown" labels
- HomeScreen shows enrollment status
- TranscriptItem has role-based icons (person=You, car=Driver)

**Phase 5 — Tests (32 new)**:
- 10 RVFMStage, 6 AggregatorStage, 2 ClassificationStage, 3 Orchestrator, 4 Enrollment regression, 6 Cosine similarity, 2 Shared ECAPA

### Files Created (1)
| File | Purpose |
|------|---------|
| `backend/tests/test_rvfm_pipeline.py` | 32 RVFM pipeline tests |

### Files Modified (17)
| File | Change |
|------|--------|
| `backend/src/core/types.py` | +speaker_role to ThreatAssessment |
| `backend/src/models/speaker_encoder.py` | Fixed method names, async thread wrapping |
| `backend/src/pipeline/stages.py` | RVFMStage tuples, ClassificationStage propagation |
| `backend/src/pipeline/orchestrator.py` | SpeakerRole enum passing, shared ECAPA |
| `backend/src/api/speakers.py` | +enrolled endpoint |
| `backend/src/api/rides.py` | +set speaker endpoint |
| `backend/src/api/websocket.py` | speaker_role in persist_threat |
| `backend/src/services/speaker_service.py` | Shared model instance |
| `backend/src/main.py` | Shared ECAPA initialization |
| `mobile/lib/providers/auth_provider.dart` | +speakerId, +isEnrolled persistence |
| `mobile/lib/presentation/screens/enrollment/enrollment_screen.dart` | Reuse speaker profile |
| `mobile/lib/services/api_service.dart` | +setRideSpeaker, +getEnrolledPassenger |
| `mobile/lib/providers/ride_provider.dart` | Auto-associate speaker on ride start |
| `mobile/lib/presentation/screens/home/home_screen.dart` | Enrollment status display |
| `mobile/lib/presentation/widgets/transcript_item.dart` | Role-based icons |
| Plus 2 more mobile files | Minor updates |

### Result
- 166/166 backend tests, 83/83 mobile tests, 0 flutter analyze issues

---

## Session 22: Device Testing + End Ride Fix + sherpa-onnx + Hybrid Path (Feb 27, 2026)

### Part A: Device Testing — 3 Issues Found
First real device test since Session 9. Tested online pipeline with Llama classifier, offline mode (Vosk), and UI flows.

| Issue | Severity | Root Cause |
|-------|----------|------------|
| End Ride button does nothing | HIGH | `stopRecording()`/`endRide()` threw silently, blocking Navigator.pop() |
| Music transcribed as speech | HIGH | Whisper transcribes everything mic picks up, music heuristic insufficient |
| Offline mode non-functional | HIGH | Vosk Hindi quality poor, keyword classifier not surfacing results |

### Part B: End Ride Fix
- Wrapped `stopRecording()` and `endRide()` in try-catch + 5s timeouts
- `Navigator.pop()` always executes (in finally block)
- HomeScreen refreshes on return from RideScreen

### Part C: Phase 3 — sherpa-onnx (Replace Vosk) ✅
- **New files**: `sherpa_service.dart` (260 lines), `model_download_service.dart` (228 lines)
- **Rewritten**: `offline_pipeline.dart`, `service_providers.dart`, `settings_screen.dart` (download UI)
- **Deleted**: `vosk_service.dart`, `vosk_service_test.dart`, `vosk-model-small-hi-0.22.zip` (42MB)
- **New tests**: sherpa_service (12), model_download_service (13), updated offline_pipeline
- Architecture: Silero VAD segments speech → buffer complete segment → Whisper tiny batch decode → emit result

### Part D: Phase 4 — Hybrid Transcript Path ✅
- Mobile sherpa-onnx ASR runs in ALL modes. Online = hybrid (transcripts forwarded to server). Offline = full (ASR + keyword classifier + local alerts).
- **Backend**: `TRANSCRIPT_SOURCE=server|client|both`, `HYBRID_TRANSCRIPT_TIMEOUT_MS=1500`
- Mobile Whisper tiny (~500ms) guarantees transcript arrives AFTER server SPEECH_END. ASRStage uses `asyncio.Event` wait with configurable timeout.
- **Latency savings**: Client transcript ~500ms vs server Whisper ~800ms = ~300ms + no GPU VRAM for Whisper

### Result
- 83/83 mobile tests, 134/134 backend tests, 0 flutter analyze issues

---

## Previous Session Status (Session 20 — Architecture Overhaul Phase 1: Llama Classifier)

### Objective
Replace the HingRoBERTa BERT classifier with Llama 3.2 3B Instruct for threat classification. The BERT classifier had catastrophic false positives on normal Hindi ride conversation — "कहा पर जाना है आपको" (Where do you want to go?) classified as CRITICAL verbal_abuse with 0.987 confidence. This made the safety app unusable in production.

### Problem
Despite 5 layers of FP mitigation (safe-gate, raised thresholds, consecutive filter, music rejection, retrained model), BERT still triggered false alerts on normal Hindi conversation. The fundamental issue: BERT pattern-matches surface features without understanding conversational context.

### Solution: Llama 3.2 3B via Ollama
- **Model**: Llama 3.2 3B Instruct, Q4_K_M quantization (~2GB GGUF)
- **Inference**: Ollama HTTP API (localhost:11434) — handles CUDA/GPU automatically
- **Prompt design**: System prompt + 8 few-shot Hindi/Hinglish examples explicitly teaching safe ride conversation patterns
- **Config toggle**: `CLASSIFIER_BACKEND=hingbert|llama|dual` — instant rollback via `.env`

### Implementation Details

#### Ollama Setup (not llama-cpp-python)
- Originally planned to use `llama-cpp-python` but Windows C++ compilation failed (no working MSVC/GCC in conda env)
- Pivoted to Ollama HTTP API — Ollama was already installed, handles CUDA internally
- Downloaded GGUF from HuggingFace, created local model via `ollama create saferide-llama -f Modelfile`
- Uses `httpx.AsyncClient` (already a dependency) for async API calls

#### LlamaClassifier (`backend/src/models/llama_classifier.py`)
- Implements existing `ThreatClassifier` ABC — drop-in replacement for HingBERTClassifier
- Returns same `ClassificationResult` dataclass (level, score, confidence, categories, probabilities)
- System prompt emphasizes: "Normal ride conversation is ALWAYS safe", "When uncertain, classify as safe"
- Few-shot examples cover all 6 categories in Hindi/Hinglish
- Robust JSON parsing with fallbacks for LLM output quirks (markdown blocks, extra text, category extraction)

#### Config + Pipeline Wiring
- Added `classifier_backend`, `llama_model_name`, `ollama_url` to `config.py`
- `ClassificationStage.__init__` reads `settings.classifier_backend` to instantiate correct model
- Default: `hingbert` (zero change to existing behavior unless toggled)

### Test Results — 12/12 Passed

| Text | Expected | Got | Conf | Time |
|------|----------|-----|------|------|
| kaha par jaana hai aapko | safe | **safe** | 0.960 | 2292ms |
| OTP dijiye | safe | **safe** | 0.980 | 2199ms |
| kitna time lagega | safe | **safe** | 0.950 | 2078ms |
| left le lo aage se | safe | **safe** | 0.970 | 2095ms |
| kitne paise lagenge | safe | **safe** | 0.990 | 2256ms |
| bhai mujhe Andheri West jaana hai | safe | **safe** | 0.960 | 2477ms |
| maar dunga tujhe | threat | **threat** | 0.960 | 2298ms |
| chup raho varna dekh lunga | intimidation | **intimidation** | 0.850 | 2884ms |
| darwaza band kar do, kahin nahi jaogi | kidnapping | **kidnapping** | 0.960 | 2575ms |
| tu bahut sundar hai mere saath chal | sexual_harassment | **sexual_harassment** | 0.850 | 2448ms |
| teri haddiyan tod dunga | threat | **threat** | 0.920 | 2203ms |
| gaali deta hai saale | verbal_abuse | **verbal_abuse** | 0.920 | 2683ms |

**Key result**: "kaha par jaana hai aapko" → **safe (0.96)** vs BERT's **verbal_abuse (0.987)**

### Performance
- **Inference**: ~2.3s avg per classification (vs BERT's 75ms)
- **Latency tradeoff**: A correct SAFE in 2.3s > a wrong CRITICAL in 75ms
- **VRAM**: ~2GB for Llama Q4_K_M (fits easily on RTX 4070 12GB)
- **Existing tests**: 134/134 backend tests still passing

### Phase 2 (Dual Evaluation): SKIPPED
User will manually test both classifiers during real phone testing rather than automated A/B evaluation.

### Files Created (2)
| File | Purpose |
|------|---------|
| `backend/src/models/llama_classifier.py` | Llama 3.2 3B classifier via Ollama HTTP API |
| `backend/models/llama/Modelfile` | Ollama model definition for local GGUF import |

### Files Modified (4)
| File | Change |
|------|--------|
| `backend/src/core/config.py` | Added `classifier_backend`, `llama_model_name`, `ollama_url` settings |
| `backend/src/pipeline/stages.py` | ClassificationStage reads config to pick HingBERT or Llama |
| `backend/src/models/__init__.py` | Export LlamaClassifier |
| `backend/requirements.txt` | Added Ollama setup comments (httpx already a dep) |

### Files Downloaded (1)
| File | Size |
|------|------|
| `backend/models/llama/llama-3.2-3b-instruct-q4_k_m.gguf` | ~2.0 GB |

### Architecture Overhaul Remaining Phases

| Phase | Status | What | Next Step |
|-------|--------|------|-----------|
| 1: Llama Classifier | ✅ **DONE** | Backend classifier via Ollama | Manual testing by user |
| 2: Dual Evaluation | ⏭️ **SKIPPED** | User will test manually | — |
| 3: sherpa-onnx ASR | ⬜ Pending | Replace Vosk with sherpa-onnx on mobile | 4-6 days |
| 4: Hybrid Path | ⬜ Pending | Mobile sends transcript + audio to server | 3-5 days |
| 5: Remove Whisper | ⬜ Pending | Config toggle to disable server ASR | 1-2 days |
| 6: Polish | ⬜ Pending | Speaker change detection, cleanup | 4-7 days |

### Rollback Strategy
- `CLASSIFIER_BACKEND=hingbert` in `.env` → instant revert to BERT, zero code changes, 30s restart
- Llama code stays in codebase permanently — additive change only

---

## Session 21: Phase 3 Planning — sherpa-onnx Mobile ASR (Feb 27, 2026)

### Objective
Plan the replacement of Vosk with sherpa-onnx on mobile for better Hindi on-device ASR quality. This is Phase 3 of the Architecture Overhaul.

### Status: PLAN APPROVED, NO CODE WRITTEN

### Key Findings
- **Whisper in sherpa-onnx is NON-STREAMING** (uses `OfflineRecognizer`, not `OnlineRecognizer`)
  - Architecture change: Silero VAD segments speech → buffer complete segment → batch decode → emit result
  - Vosk gave true streaming partials; sherpa-onnx emits "[Listening...]" pseudo-partials during active speech
- **Model choice**: Whisper tiny multilingual int8 (~104MB total: encoder 12.9MB + decoder 89.9MB + tokens 817KB + Silero VAD 2MB)
  - Downloaded on first run from HuggingFace, NOT bundled in APK
  - Stored in `getApplicationDocumentsDirectory()/sherpa_models/`
- **sherpa_onnx Dart package** (pub.dev, ~1.12.27):
  - `initBindings()` → `OfflineRecognizer` (Whisper) + `VoiceActivityDetector` (Silero VAD)
  - VAD requires exactly `windowSize` (512) samples per call → need sample buffer
  - Audio: Float32List normalized -1.0 to 1.0, 16kHz mono
  - Manual `.free()` on recognizer, stream, VAD

### Implementation Plan (15 files, approved)
1. Add `sherpa_onnx` to pubspec.yaml (remove `vosk_flutter`)
2. Create `model_download_service.dart` (~150 lines) + tests — downloads models via Dio with progress
3. Create `sherpa_service.dart` (~280 lines) + tests — OfflineRecognizer + Silero VAD wrapper
4. Update `offline_pipeline.dart` — swap VoskService → SherpaService
5. Update `service_providers.dart` — swap providers
6. Update UI screens — settings: model download card; home: model check before ride
7. Remove `vosk_flutter` from pubspec, remove 42MB bundled model asset, remove gradle namespace hack
8. Deprecate `vosk_service.dart` (kept for rollback)
9. Run `flutter analyze` + `flutter test`

### Rollback Steps
1. `pubspec.yaml`: Restore `vosk_flutter: ^0.3.48`, restore `dependency_overrides`, restore `assets/models/vosk-model-small-hi-0.22.zip` asset
2. `offline_pipeline.dart`: Revert `SherpaService` → `VoskService`, revert `SherpaInitState` → `VoskInitState`
3. `service_providers.dart`: Revert `sherpaServiceProvider` → `voskServiceProvider`, remove `modelDownloadServiceProvider`
4. `android/build.gradle.kts`: Restore vosk namespace fix hack
5. `home_screen.dart`: Revert any model-download-check changes
6. `settings_screen.dart`: Remove speech model download section
7. New files (`sherpa_service.dart`, `model_download_service.dart`) can simply be deleted
8. Vosk code is deprecated but never deleted — all existing Vosk tests remain intact

### Graceful Degradation (No Model Downloaded)
- Ride can still start — online mode works via WebSocket
- Offline mode falls back to keyword-only detection (KeywordClassifier still works)
- Settings screen shows "Download Hindi Speech Model (104MB)" button
- First ride prompt: dialog asking to download model (skippable)

---

## Session 19: Vosk On-Device ASR (Feb 26, 2026)

### Objective
Replace `speech_to_text` (Android SpeechRecognizer) with `vosk_flutter` for offline ASR. `speech_to_text` required manual Hindi language pack download — unacceptable for a safety app.

### What Changed
- Added `vosk_flutter` (^0.3.48) bundling `vosk-model-small-hi-0.22.zip` (42MB) in APK
- Unified audio path: single PCM stream feeds WebSocket (online) or Vosk (offline)
- 27 new mobile tests (vosk_service_test, offline_pipeline_test). Total: 68 mobile tests.
- Removed unused deps: speech_to_text, flutter_bloc, equatable, bloc_test

### Files
- **Created**: `vosk_service.dart`, `vosk_service_test.dart`, `offline_pipeline_test.dart`
- **Modified**: `offline_pipeline.dart`, `audio_service.dart`, `ride_provider.dart`, `service_providers.dart`, `websocket_service.dart`, `home_screen.dart`, `ride_screen.dart`, `pubspec.yaml`, `build.gradle.kts`

---

## Previous Session (Session 18 — Security Fixes)

(moved from "Current Session" — see below)

---

## Previous Session Status (Session 17 — Tier 5: On-Device ML + FP Reduction)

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

## Previous Session (Session 18 — Security Fixes, Feb 26, 2026)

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

## Honest Audit (Updated Feb 27, 2026 — Post Session 25)

### What's Been Built and Works (Code-Level)
- **Full ML pipeline**: Audio → NR → VAD → MusicFilter → [ASR|RVFM] → Aggregator → Classifier → WS+DB
- **Llama 3.2 3B classifier**: 12/12 correct on Hindi, 0 false positives (S20)
- **MusicFilterStage**: 4 spectral features, ~15ms, rejects high-confidence music (S24)
- **RVFM end-to-end**: Enrollment → ride association → live matching → role display (S23, 11 bugs fixed)
- **Google Sign-In + JWT**: Production-grade auth, ALL dev bypasses removed, 61 adversarial tests (S25)
- **sherpa-onnx on-device ASR**: Whisper tiny int8 + Silero VAD, ~104MB download (S22)
- **Hybrid transcript path**: Mobile ASR → server, saves ~300ms + GPU VRAM (S22)
- **Alert system**: Manual SOS, auto-escalation (30s), emergency contacts, local notifications (S16)
- **WebSocket**: Auth, ride ownership, rate limiting, exponential backoff reconnect (S18)
- **Mobile**: 6 screens, Riverpod state, Google profile, speaker roles in transcripts, offline detection
- **299 tests passing** (216 backend + 83 mobile), 0 flutter analyze issues

### What's Still Untested on Device
- **Google Sign-In flow** — needs Google Cloud Console OAuth setup first
- **sherpa-onnx ASR quality** — model download + Hindi transcription on real device
- **Hybrid transcript path** — online ASR forwarding to server
- **RVFM speaker matching** — enrollment → real-time matching during ride
- **MusicFilterStage** — music rejection with actual car radio/Bluetooth audio
- **Full alert→SOS→notification chain** — end-to-end emergency flow
- **Online→Offline switching** — under real network drop
- **Release APK/AAB** — never built
- **Battery drain** — 1-hour continuous ride monitoring

### Critical Issues (Remaining)

| Severity | Issue | Location | Status |
|----------|-------|----------|--------|
| **CRITICAL** | `.env` with secrets possibly in git history | `.env` | ⚠️ Open — rotate secrets before production |
| **HIGH** | WS token in URL query param | `websocket.py` | ⚠️ Open — use WSS in production (token is JWT with 1h expiry) |
| **MEDIUM** | docker-compose references missing init script | `scripts/init-db.sql` | ⚠️ Open |
| **MEDIUM** | Redis configured but unused | `config.py` | ⚠️ Open |
| **MEDIUM** | 42 bare `except Exception` | Backend-wide | ⚠️ Open |
| **MEDIUM** | DB pool 5+10 — bottleneck at ~10 users | `config.py` | ⚠️ Open |
| **LOW** | Ollama required for Llama classifier | External dependency | ⚠️ Needs cloud deployment strategy |

### Previously Fixed Issues

| Severity | Issue | Fixed In |
|----------|-------|----------|
| **CRITICAL** | Classifier catastrophic FP on normal Hindi (BERT 0.987 verbal_abuse on safe text) | ✅ S20 — Llama 3.2 3B |
| **CRITICAL** | WebSocket ride_id ownership NOT validated | ✅ S18 |
| **CRITICAL** | CORS = `[]` in production | ✅ S18 |
| **HIGH** | End Ride button does nothing | ✅ S22 |
| **HIGH** | Music transcribed as speech (no discrimination) | ✅ S24 — MusicFilterStage |
| **HIGH** | RVFM always returns UNKNOWN (no speaker diarization) | ✅ S23 — 11 bugs fixed |
| **HIGH** | Offline mode non-functional (Vosk poor quality) | ✅ S22 — sherpa-onnx |
| **HIGH** | Auth is dev stub (any string = valid user) | ✅ S25 — Google Sign-In + JWT |
| **HIGH** | Mobile WS sends no auth token | ✅ S18 |
| **HIGH** | Auth dev bypass accepts empty tokens | ✅ S18 |
| **HIGH** | No rate limiting | ✅ S18 |
| **MEDIUM** | No production config validation | ✅ S18 |

### Honest Numbers (Post S25)

| Area | Post-S22 (Device Test) | Post-S25 (Current) |
|------|------------------------|--------------------|
| Feature Completion | ~80% | **~95%** |
| Production Readiness | ~40-45% | **~55-60%** |
| Backend Tests | 134 | **216** (+82) |
| Mobile Tests | 68 | **83** (+15) |
| Total Tests | 202 | **299** (+97) |
| Integration Tests | Zero | **Zero** (planned) |
| Critical/High Issues | 6 remaining | **2 remaining** (from 6→2) |

### Path to Production (Revised Estimate: 3-5 Weeks)

| Phase | Est. | What | Status |
|-------|------|------|--------|
| Classifier overhaul | ~~1w~~ | Replace BERT with Llama 3.2 3B | ✅ Done (S20) |
| Security fixes (core) | ~~1-2w~~ | WS ride validation, CORS, rate limiting | ✅ Done (S18) |
| Device bug fixes | ~~0.5-1w~~ | End Ride button, offline pipeline debug | ✅ Done (S22) |
| On-device ASR upgrade | ~~1w~~ | Replace Vosk with sherpa-onnx | ✅ Done (S22) |
| Music vs speech discrimination | ~~1w~~ | MusicFilterStage with spectral features | ✅ Done (S24) |
| Speaker diarization wiring | ~~0.5-1w~~ | Enrollment → RVFM → live pipeline | ✅ Done (S23) |
| Hybrid transcript path | ~~1w~~ | Mobile sends transcript + audio | ✅ Done (S22) |
| Production auth | ~~1w~~ | Google Sign-In + JWT | ✅ Done (S25) |
| **Manual testing + bug fixes** | **1-2w** | **80+ test cases across 6 layers** | 🔄 **Starting** |
| **Cloud deployment** | **1w** | **GPU instance, WSS, monitoring** | ⬜ Pending |
| **Play Store prep** | **1w** | **Privacy policy, AAB signing, listing** | ⬜ Pending |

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

## Items Requiring Action

### HIGH PRIORITY (Testing Phase Prerequisites)

| Item | Description | Phase | Status |
|------|-------------|-------|--------|
| **Google Cloud Console OAuth** | Create Android + Web OAuth 2.0 Client IDs, set GOOGLE_CLIENT_ID in .env | P13 | ⬜ Required for auth testing |
| **Device Testing** | Run manual testing plan Layer 0-4 | P13 | 🔄 Starting |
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
| Manual Testing Phase | Execute 80+ test cases from docs/TESTING-PLAN.md | P13 | 🔄 Starting |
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
| P4-003 | Setup authentication middleware (JWT) | ✅ Done (S25) — Google Sign-In + JWT, ALL dev bypasses removed |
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

### Phase 4 (continued): Auth Endpoints (Session 25)

| Task ID | Task | Status |
|---------|------|--------|
| P4-022 | POST /auth/google (Google Sign-In) | ✅ Done (S25) |
| P4-023 | POST /auth/refresh (Token rotation) | ✅ Done (S25) |
| P4-024 | GET /auth/me (User info) | ✅ Done (S25) |
| P4-025 | POST /auth/logout (Revoke tokens) | ✅ Done (S25) |
| P4-026 | PUT /api/v1/rides/{id}/speaker (Associate speaker) | ✅ Done (S23) |
| P4-027 | GET /api/v1/speakers/me/enrolled (Enrollment check) | ✅ Done (S23) |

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

### Phase 7: On-Device ML ✅ (Sessions 17, 19, 22)

| Task ID | Task | Status |
|---------|------|--------|
| P7-001 | Keyword classifier (Dart) | ✅ Done (S17) |
| P7-002 | Offline pipeline orchestrator | ✅ Done (S17, rewritten S22) |
| P7-003 | Offline event queue (SharedPreferences) | ✅ Done (S17) |
| P7-004 | Vosk on-device ASR | ✅ Done (S19) → Replaced by sherpa-onnx (S22) |
| P7-005 | sherpa-onnx Whisper tiny + Silero VAD | ✅ Done (S22) |
| P7-006 | Model download service | ✅ Done (S22) |
| P7-007 | Hybrid transcript path | ✅ Done (S22) |

### Phase 8: Integration Testing 🔄 (IN PROGRESS — ~90%)

| Task ID | Task | Status |
|---------|------|--------|
| P8-001 | Backend health check working | ✅ Done |
| P8-002 | ML pipeline initializes on startup | ✅ Done (ENABLE_PIPELINE_ON_STARTUP=true) |
| P8-003 | CUDA GPU acceleration verified | ✅ Done (RTX 4070) |
| P8-004 | WebSocket connection established | ✅ Done |
| P8-005 | Audio streaming from app to backend | ✅ Done (physical device, continuous) |
| P8-006 | VAD speech detection working | ✅ Done (sample-count duration fix) |
| P8-007 | ASR transcription working | ✅ Done — thread pool (S11), hybrid path (S22) |
| P8-008 | Threat classification working | ✅ Done — HingRoBERTa fine-tuned (F1-macro=0.932), keyword tier + BERT tier both active |
| P8-009 | Results sent back to app via WebSocket | ✅ Done (transcripts + threats in UI) |
| P8-010 | Pipeline results persisted to DB | ✅ Done (Session 11) — TranscriptLog/ThreatLog writes via pipeline callbacks |
| P8-011 | RVFM identifies speakers from enrollment | ✅ Done (Session 11) — Loads enrolled speakers on WebSocket connect |
| P8-012 | Full end-to-end happy path test | ✅ Done (physical device, Feb 6) |
| P8-013 | Error recovery and reconnection | ✅ Done (Session 14) — Exponential backoff 1s→30s cap, unlimited retries |
| P8-014 | Offline/degraded mode | ✅ Done (S22) — sherpa-onnx + keyword classifier + offline queue |
| P8-015 | Music vs speech discrimination | ✅ Done (S24) — MusicFilterStage with 4 spectral features |
| P8-016 | RVFM speaker ID in live pipeline | ✅ Done (S23) — 11 bugs fixed, fully wired |
| P8-017 | Hybrid transcript path | ✅ Done (S22) — mobile ASR → server, saves ~300ms |
| P8-018 | Production auth (Google Sign-In) | ✅ Done (S25) — JWT with rotation, all bypasses removed |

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

### Phase 10: Testing ✅ (Sessions 16, 17, 18, 22, 23, 24, 25)

| Task ID | Task | Status |
|---------|------|--------|
| P10-001 | Test infrastructure (conftest.py, fixtures, make_test_jwt) | ✅ Done (S16+S25) |
| P10-002 | Rides API endpoint tests (11) | ✅ Done (S16) |
| P10-003 | Alerts API endpoint tests (11) | ✅ Done (S16) |
| P10-004 | Speakers API endpoint tests (8) | ✅ Done (S16) |
| P10-005 | RideService + SpeakerService unit tests (18) | ✅ Done (S16) |
| P10-006 | Auth JWT + attack tests (22) | ✅ Done (S16→S25: 5→22 tests) |
| P10-007 | Notification service tests (11) | ✅ Done (S16) |
| P10-008 | Core module tests (36, pre-existing) | ✅ Done |
| P10-009 | AlertScreen widget tests (4) | ✅ Done (S16) |
| P10-010 | RideScreen widget tests (6) | ✅ Done (S16) |
| P10-011 | Login widget test (1, pre-existing) | ✅ Done |
| P10-012 | Google auth endpoint tests (21) | ✅ Done (S25) |
| P10-013 | WebSocket auth + ownership tests (18) | ✅ Done (S18+S25) |
| P10-014 | Music filter / classifier FP tests (12) | ✅ Done (S24) |
| P10-015 | RVFM pipeline tests (32) | ✅ Done (S23) |
| P10-016 | sherpa-onnx service tests (12) | ✅ Done (S22) |
| P10-017 | Model download service tests (13) | ✅ Done (S22) |
| P10-018 | Offline pipeline tests (27) | ✅ Done (S19+S22) |
| P10-019 | Keyword classifier tests (17) | ✅ Done (S17) |
| P10-020 | Manual testing plan (80+ test cases, 6 layers) | ✅ Created — `docs/TESTING-PLAN.md` |

---

## File Structure (Current State — Post S25)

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
│   ├── requirements.txt              ✅ (+google-auth, slowapi)
│   ├── .env.example                  ✅
│   ├── alembic.ini                   ✅ (S11)
│   ├── alembic/                      ✅ (S11+S25)
│   │   ├── env.py                    ✅ (Async migration environment)
│   │   └── versions/
│   │       ├── 402037715364_initial_schema.py  ✅ (S11)
│   │       └── 5e11fc61d0c4_add_google_auth.py ✅ (S25)
│   │
│   ├── src/
│   │   ├── __init__.py               ✅
│   │   ├── main.py                   ✅ (FastAPI app, routers, security headers)
│   │   │
│   │   ├── core/                     ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── config.py             ✅ (Pydantic settings — all ML, auth, music filter, hybrid config)
│   │   │   ├── logging.py            ✅ (Loguru setup)
│   │   │   ├── types.py              ✅ (Enums, dataclasses — +speaker_role in ThreatAssessment S23)
│   │   │   └── exceptions.py         ✅ (Custom exceptions)
│   │   │
│   │   ├── db/                       ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── base.py               ✅ (SQLAlchemy async)
│   │   │   └── models.py             ✅ (User, Ride, Speaker, Alert, TranscriptLog, ThreatLog, RefreshToken)
│   │   │
│   │   ├── services/                 ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── base.py               ✅ (BaseService CRUD)
│   │   │   ├── ride_service.py       ✅ (Ride management)
│   │   │   ├── speaker_service.py    ✅ (RVFM matching — shared ECAPA model S23)
│   │   │   └── notification/         ✅ (S16)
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
│   │   │   ├── asr.py                ✅ (WhisperASR — hybrid transcript path S22)
│   │   │   ├── speaker_encoder.py    ✅ (ECAPASpeakerEncoder — async thread wrapping S23)
│   │   │   ├── classifier.py         ✅ (HingBERTClassifier)
│   │   │   ├── llama_classifier.py   ✅ (LlamaClassifier via Ollama S20)
│   │   │   └── noise_reduction.py    ✅ (DeepFilterNet3, RNNoise — NR DISABLED)
│   │   │
│   │   ├── pipeline/                 ✅ COMPLETE
│   │   │   ├── __init__.py           ✅ (+MusicFilterStage export S24)
│   │   │   ├── base.py               ✅ (PipelineStage base)
│   │   │   ├── stages.py             ✅ (NR, VAD, MusicFilter S24, ASR+hybrid, RVFM, Aggregator, Classifier)
│   │   │   └── orchestrator.py       ✅ (Pipeline orchestrator — shared ECAPA, MusicFilter wiring)
│   │   │
│   │   ├── api/                      ✅ COMPLETE
│   │   │   ├── __init__.py           ✅
│   │   │   ├── auth.py               ✅ (Google Sign-In, refresh, me, logout S25)
│   │   │   ├── deps.py               ✅ (JWT-only auth — ALL dev bypasses removed S25)
│   │   │   ├── schemas.py            ✅ (Pydantic request/response)
│   │   │   ├── rides.py              ✅ (Rides CRUD + set speaker S23)
│   │   │   ├── speakers.py           ✅ (Speaker enrollment + enrolled check S23)
│   │   │   ├── alerts.py             ✅ (Alert management + auto-escalation)
│   │   │   ├── emergency_contacts.py ✅ (Emergency contact CRUD S16)
│   │   │   └── websocket.py          ✅ (WS audio + JWT auth + hybrid transcript handler)
│   │   │
│   │   └── utils/
│   │       └── __init__.py           ✅
│   │
│   ├── training/                      ✅ Training pipeline (S12+S17)
│   │   ├── __init__.py               ✅
│   │   ├── requirements-train.txt    ✅
│   │   ├── config.py                 ✅
│   │   ├── losses.py                 ✅ (Asymmetric Loss + Weighted ASL)
│   │   ├── prepare_dataset.py        ✅
│   │   ├── synthetic_data.py         ✅
│   │   ├── train.py                  ✅
│   │   ├── evaluate.py               ✅
│   │   ├── export_model.py           ✅
│   │   ├── export_onnx.py            ✅ (S17)
│   │   └── outputs/                  ✅
│   │
│   ├── models/
│   │   ├── threat_classifier/        ✅ HingRoBERTa (1.1GB)
│   │   │   ├── config.json, model.safetensors, tokenizer.json, optimal_thresholds.json
│   │   └── llama/                    ✅ Llama 3.2 3B (S20)
│   │       ├── Modelfile             ✅
│   │       └── llama-3.2-3b-instruct-q4_k_m.gguf  ✅ (~2GB)
│   │
│   ├── tests/                        ✅ 216 TESTS (S16+S18+S23+S25)
│   │   ├── __init__.py               ✅
│   │   ├── conftest.py               ✅ (Fixtures + make_test_jwt S25)
│   │   ├── test_core.py              ✅ (36 tests)
│   │   ├── test_services.py          ✅ (18 tests)
│   │   ├── test_api_rides.py         ✅ (11 tests)
│   │   ├── test_api_alerts.py        ✅ (11 tests)
│   │   ├── test_api_speakers.py      ✅ (8 tests)
│   │   ├── test_auth.py              ✅ (22 tests — JWT + attacks S25)
│   │   ├── test_auth_google.py       ✅ (21 tests — Google auth S25)
│   │   ├── test_websocket_auth.py    ✅ (18 tests — WS auth + ownership S18+S25)
│   │   ├── test_notification.py      ✅ (11 tests)
│   │   ├── test_classifier_fp.py     ✅ (12 tests — music filter S24)
│   │   └── test_rvfm_pipeline.py     ✅ (32 tests — RVFM pipeline S23)
│   └── test_audio_websocket.py       ✅ (Pipeline test script)
│
├── mobile/
│   ├── pubspec.yaml                  ✅ (+sherpa_onnx, google_sign_in, flutter_secure_storage)
│   ├── android/                      ✅
│   ├── lib/
│   │   ├── main.dart                 ✅ (ProviderScope, auth guard, notifications)
│   │   ├── core/
│   │   │   ├── config/
│   │   │   │   └── app_config.dart   ✅ (+googleWebClientId)
│   │   │   └── theme/
│   │   │       └── app_theme.dart    ✅
│   │   ├── data/
│   │   │   └── models/
│   │   │       └── ride_model.dart   ✅
│   │   ├── services/
│   │   │   ├── api_service.dart      ✅ (Auth + Dio interceptor S25)
│   │   │   ├── websocket_service.dart ✅ (JWT auth, sendTranscript S22)
│   │   │   ├── audio_service.dart    ✅ (Hybrid routing, always-on pipeline S22)
│   │   │   ├── notification_service.dart ✅ (Local notifications S16)
│   │   │   ├── sherpa_service.dart    ✅ (sherpa-onnx Whisper + VAD S22)
│   │   │   ├── model_download_service.dart ✅ (104MB model download S22)
│   │   │   ├── offline_pipeline.dart ✅ (sherpa-onnx pipeline + hybrid mode S22)
│   │   │   ├── offline_queue.dart    ✅ (Offline event persistence S17)
│   │   │   └── keyword_classifier.dart ✅ (Hindi keyword detection S17)
│   │   ├── providers/
│   │   │   ├── auth_provider.dart    ✅ (Google Sign-In + secure storage S25)
│   │   │   ├── ride_provider.dart    ✅ (Ride lifecycle + speaker association S23)
│   │   │   ├── websocket_provider.dart ✅
│   │   │   ├── audio_provider.dart   ✅
│   │   │   └── service_providers.dart ✅ (sherpa + model download providers S22)
│   │   └── presentation/
│   │       ├── screens/
│   │       │   ├── auth/
│   │       │   │   └── login_screen.dart  ✅ (Google Sign-In button S25)
│   │       │   ├── home/
│   │       │   │   └── home_screen.dart   ✅ (Enrollment status, model check)
│   │       │   ├── ride/
│   │       │   │   └── ride_screen.dart   ✅ (Monitoring + speaker roles)
│   │       │   ├── alert/
│   │       │   │   └── alert_screen.dart  ✅ (Countdown + SOS)
│   │       │   ├── enrollment/
│   │       │   │   └── enrollment_screen.dart ✅ (Voice recording + save to auth S23)
│   │       │   └── settings/
│   │       │       └── settings_screen.dart ✅ (Google profile + model download S22+S25)
│   │       └── widgets/
│   │           └── transcript_item.dart   ✅ (Role-based icons S23)
│   └── test/                         ✅ 83 TESTS
│       ├── widget_test.dart          ✅
│       ├── screens/
│       │   ├── alert_screen_test.dart ✅ (4 tests)
│       │   └── ride_screen_test.dart  ✅ (6 tests)
│       └── services/
│           ├── sherpa_service_test.dart ✅ (12 tests S22)
│           ├── model_download_service_test.dart ✅ (13 tests S22)
│           ├── offline_pipeline_test.dart ✅ (27 tests S19+S22)
│           └── keyword_classifier_test.dart ✅ (17 tests S17)
│
├── models/                           ✅ (placeholder)
├── scripts/
│   └── init-db.sql                   ✅
├── deployments/                      ✅ (placeholder)
│
└── docs/
    ├── ARCHITECTURE.md               ✅
    ├── IMPLEMENTATION-PLAN.md        ✅
    ├── API-TESTING-GUIDE.md          ✅
    ├── TESTING-PLAN.md               ✅ (NEW! — 80+ test cases, 6 layers)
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

5. **Threat Classifier** — Two options via `CLASSIFIER_BACKEND` config:
   - **Llama 3.2 3B** (`models/llama_classifier.py`, default): Via Ollama HTTP API, ~2.3s inference, **12/12 correct on Hindi, 0 false positives**. System prompt + 8 few-shot examples. Requires `ollama serve`.
   - **HingRoBERTa** (`models/classifier.py`, fallback): Fine-tuned on 19,735 samples, F1-macro=0.932, ~12ms inference. Multi-tier: keywords + transformer. **High FP rate on real Hindi — superseded by Llama.**
   - 6 categories: safe, verbal_abuse, threat, sexual_harassment, intimidation, kidnapping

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

5. **MusicFilterStage** (NEW S24): Music vs speech discrimination
   - 4 spectral features: flatness, MFCC delta variance, centroid CV, autocorrelation
   - Rejects high-confidence music (score > 0.65), passes speech
   - ~15ms latency, configurable via `ENABLE_MUSIC_FILTER`

6. **ClassificationStage**: Threat detection with Llama 3.2 3B (or HingBERT fallback)
   - Llama: Ollama HTTP API, ~2.3s inference, 12/12 correct, 0 FP
   - Propagates speaker_role from RVFM (S23)
   - ThreatAssessment output with categories

7. **AggregatorStage**: Combines parallel results
   - Merges ASR + RVFM outputs
   - Timeout handling for slow RVFM

**Pipeline Architecture (Post S24 — MusicFilter + Hybrid Path):**
```
Audio → VAD (Silero, 1.8s hangover) → MusicFilter (4 spectral features, ~15ms)
                                              ↓ (speech passes, music rejected)
                                      [ASR | RVFM parallel] → Aggregator → Classifier (Llama) → Output
                                       └──────────────────┘
                                            ~800ms total

Hybrid Path (when mobile sherpa-onnx active):
  Mobile: Whisper tiny → client_transcript → WS → Server ASR skips Whisper → Classifier
  Saves: ~300ms + Whisper GPU VRAM on server

Latency Budget:
- VAD: ~13ms (+ 1.8s silence hangover before emitting segment)
- MusicFilter: ~15ms (librosa spectral analysis)
- RVFM: ~40ms  ┐
- ASR: ~500-800ms (server) or ~500ms (mobile hybrid)  ├─ Parallel
- Classifier (Llama): ~2300ms
─────────────────────
Total: ~2500ms from speech end to classification (+ 1.8s silence hangover)

Notes:
- NR stage (DeepFilterNet3) exists but DISABLED — resampling artifacts degrade Hindi
- MusicFilter: score > 0.65 = music rejected, no ASR/classification
- Hybrid: mobile ASR arrives before server timeout → server skips Whisper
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

### Mobile App Foundation (Phase 5) - 99% COMPLETE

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

## Development Journey — All Tiers Complete

### TIER 1: Backend Fixes ✅ (Session 11)
DB persistence, RVFM bridge, Whisper thread pool, JWT auth, Alembic migrations.

### TIER 2: ML Classifier ✅ (Sessions 12, 17, 20)
HingRoBERTa fine-tuning (S12), FP reduction (S17), **Llama 3.2 3B replacement (S20)** — 12/12 correct, 0 FP.

### TIER 3: Mobile Hardening ✅ (Session 14)
Riverpod state management, 6 screens, error handling, dependency cleanup.

### TIER 4: Alert System ✅ (Session 16)
Pluggable notification backends, auto-escalation, emergency contacts, local notifications.

### TIER 5: Architecture Overhaul ✅ (Sessions 20-25)

| Phase | Task | Session | Status |
|-------|------|---------|--------|
| Phase 1 | Llama 3.2 3B classifier | S20 | ✅ Done |
| Phase 2 | Dual evaluation | S20 | ⏭️ Skipped (manual testing) |
| Phase 3 | sherpa-onnx (replace Vosk) | S22 | ✅ Done |
| Phase 4 | Hybrid transcript path | S22 | ✅ Done |
| Phase 5 | Lazy-load Whisper | S22 | ✅ Done |
| — | End Ride button fix | S22 | ✅ Done |
| — | RVFM end-to-end wiring | S23 | ✅ Done |
| — | Music filter (MusicFilterStage) | S24 | ✅ Done |
| — | Google Sign-In + JWT auth | S25 | ✅ Done |

### TIER 6: Testing & Deployment 🔄 (Current)

| # | Task | Priority | Status |
|---|------|----------|--------|
| 1 | **Manual testing (80+ test cases)** | **HIGH** | 🔄 **Starting** — `docs/TESTING-PLAN.md` created |
| 2 | **Cloud deployment** (GPU instance, WSS, monitoring) | HIGH | ⬜ Pending |
| 3 | **Play Store prep** (privacy policy, AAB signing, listing) | HIGH | ⬜ Pending |
| 4 | **Twilio/FCM activation** (needs API keys) | Medium | ⬜ Pending |
| 5 | **Secrets rotation** (.env audit, git history cleanup) | Medium | ⬜ Pending |

### Critical Path Visualization

```
TIER 1 ✅   TIER 2 ✅   TIER 3 ✅   TIER 4 ✅   TIER 5 ✅        TIER 6 🔄
─────────   ─────────   ─────────   ─────────   ──────────────   ─────────────────
[Fixes]  →  [BERT]   →  [Mobile] →  [Alerts] →  [Architecture] → [Testing Phase]
  S11        S12+17      S14         S16         S20-25            S26+
                                                   │
                                     ┌─────────────┼─────────────┐
                                     │             │             │
                                  [Llama]    [sherpa-onnx]  [Auth+RVFM]
                                   S20         S22          S23+S25
                                              +hybrid       +music S24
                                              +end ride

                                                          ← YOU ARE HERE
                                                          (Entering Testing Phase)
```

---

## Testing Instructions

### Run Backend Tests (216 tests)
```bash
cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
conda activate saferide
python -m pytest tests/ -v --cov=src --cov-report=term-missing
```

### Run Mobile Tests (83 tests)
```bash
cd E:\ML_WORK\ML_WORK\SafeRide-V2\mobile
flutter test
```

### Start Backend Server (Development)
```bash
# 1. Start Ollama (separate terminal)
ollama serve

# 2. Start backend
cd E:/ML_WORK/ML_WORK/SafeRide-V2/backend
conda activate saferide
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
# Server at http://localhost:8000
# API docs at http://localhost:8000/docs
```

### Set Up Physical Device
```bash
# ADB port forward (run once per USB connection)
adb reverse tcp:8000 tcp:8000

# Build and run Flutter app
cd E:\ML_WORK\ML_WORK\SafeRide-V2\mobile
flutter run
```

### Test API Endpoints (Requires JWT Auth)
```bash
# Health check (no auth needed)
curl http://localhost:8000/health

# All other endpoints require JWT Bearer token from Google Sign-In flow
# See docs/TESTING-PLAN.md Layer 1 for complete curl test commands
```

### Manual Testing Plan
See `docs/TESTING-PLAN.md` for the comprehensive 80+ test case plan covering:
- Layer 0: Environment setup
- Layer 1: Backend isolation (curl)
- Layer 2: Mobile isolation (device)
- Layer 3: Integration (E2E)
- Layer 4: Real-world stress
- Layer 5: Regression checklist

---

## Session Log

### Session 25: February 27, 2026 — Google Sign-In + JWT Auth (Production-Grade)
- **Objective:** Replace dev-mode auth stub with production-grade Google Sign-In + JWT. Remove ALL dev bypasses.
- **Backend (10 steps):** +google-auth dep, config (google_client_id, jwt_access/refresh expiry), DB (User +google_id +profile_picture_url, NEW RefreshToken model), NEW auth.py (4 endpoints), deps.py ALL dev bypasses removed, websocket.py ALL dev bypasses removed, main.py +auth_router +security headers, Alembic migration, 61 new auth tests
- **Mobile (7 steps):** +google_sign_in +flutter_secure_storage, app_config +googleWebClientId, api_service complete rewrite (auth + Dio interceptor), auth_provider complete rewrite (Google Sign-In + secure storage), login_screen rewrite, ride_provider WS token → accessToken, settings_screen Google profile
- **Result:** 216/216 backend tests, 0 flutter analyze issues
- **Files:** 3 created, 12 modified

### Session 24: February 27, 2026 — Music vs Speech Discrimination
- **Objective:** Fix music-as-speech pollution found during device testing (S22)
- **Solution:** New MusicFilterStage between VAD and ASR/RVFM. 4 spectral features from librosa (flatness, MFCC delta, centroid CV, autocorrelation). Score > 0.65 = rejected.
- **Config:** `ENABLE_MUSIC_FILTER=true/false`, `MUSIC_CONFIDENCE_THRESHOLD=0.65`
- **Result:** 175/175 backend tests, ~15ms latency per segment
- **Files:** 5 modified (config.py, stages.py, orchestrator.py, __init__.py, test_classifier_fp.py)

### Session 23: February 27, 2026 — RVFM End-to-End Wiring
- **Objective:** Fix RVFM always returning UNKNOWN during rides. 11 bugs found and fixed across 18 files.
- **5 Phases:** Type/model fixes (4 bugs), pipeline fixes (6 bugs), API additions (2 endpoints), mobile fixes (7 changes), tests (32 new)
- **Key fixes:** speaker_role in ThreatAssessment, ECAPA method names, async thread wrapping, RVFMStage tuples, shared ECAPA model, speaker→ride association, enrollment persistence
- **Result:** 166/166 backend, 83/83 mobile, 0 flutter analyze issues
- **Files:** 1 created (test_rvfm_pipeline.py), 17 modified

### Session 22: February 27, 2026 — Device Testing + End Ride + sherpa-onnx + Hybrid Path
- **Part A:** Device testing found 3 major issues (End Ride broken, music pollution, offline broken)
- **Part B:** End Ride fix — try-catch + 5s timeouts + Navigator.pop in finally block
- **Part C:** Phase 3 sherpa-onnx COMPLETE — replaced Vosk, 25 new mobile tests
- **Part D:** Phase 4 hybrid transcript path COMPLETE — mobile ASR → server, saves ~300ms
- **Result:** 83/83 mobile, 134/134 backend, 0 flutter analyze issues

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
