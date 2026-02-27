# SafeRide v2 - Implementation Plan

> **Version:** 2.0
> **Date:** February 27, 2026
> **Status:** All development phases complete. Google Sign-In + JWT auth ✅ + Llama 3.2 3B classifier ✅ + sherpa-onnx mobile ASR ✅ + hybrid transcript path ✅ + RVFM wired E2E ✅ + MusicFilter ✅. 299 tests (216 backend + 83 mobile). ~95% features, ~55-60% production ready. Entering manual testing phase.
> **Total Estimated Duration:** 12-14 Weeks (original) + 3-5 weeks (architecture overhaul) + 1-2 weeks (adversarial testing)
> **Actual Elapsed:** ~4 weeks (Sessions 1-25, Feb 1-27, 2026)

---

## Table of Contents

1. [Implementation Overview](#1-implementation-overview)
2. [Phase 0: Project Setup & Infrastructure](#2-phase-0-project-setup--infrastructure)
3. [Phase 1: Backend Core Development](#3-phase-1-backend-core-development)
4. [Phase 2: ML Pipeline Integration](#4-phase-2-ml-pipeline-integration)
5. [Phase 3: RVFM Implementation](#5-phase-3-rvfm-implementation)
6. [Phase 4: API & WebSocket Development](#6-phase-4-api--websocket-development)
7. [Phase 5: Mobile App Foundation](#7-phase-5-mobile-app-foundation)
8. [Phase 6: Mobile UI Development](#8-phase-6-mobile-ui-development)
9. [Phase 7: On-Device ML Integration](#9-phase-7-on-device-ml-integration)
10. [Phase 8: Mobile-Backend Integration](#10-phase-8-mobile-backend-integration)
11. [Phase 9: Alert System & Emergency Services](#11-phase-9-alert-system--emergency-services)
12. [Phase 10: Testing & Quality Assurance](#12-phase-10-testing--quality-assurance)
13. [Phase 11: Performance Optimization](#13-phase-11-performance-optimization)
14. [Phase 12: Deployment & Release](#14-phase-12-deployment--release)
15. [Phase 13: Adversarial Testing & Hardening](#15-phase-13-adversarial-testing--hardening)
16. [Dependencies & Critical Path](#16-dependencies--critical-path)
17. [Risk Assessment & Mitigation](#17-risk-assessment--mitigation)
18. [Resource Requirements](#18-resource-requirements)
19. [Milestones & Deliverables Summary](#19-milestones--deliverables-summary)

---

## 1. Implementation Overview

### 1.1 Project Timeline

```
Week    1    2    3    4    5    6    7    8    9   10   11   12   13   14
        │    │    │    │    │    │    │    │    │    │    │    │    │    │
Phase 0 ████│    │    │    │    │    │    │    │    │    │    │    │    │  Setup
Phase 1 │████████│    │    │    │    │    │    │    │    │    │    │    │  Backend Core
Phase 2 │    │████████│    │    │    │    │    │    │    │    │    │    │  ML Pipeline
Phase 3 │    │    │████│    │    │    │    │    │    │    │    │    │    │  RVFM
Phase 4 │    │    │████████│    │    │    │    │    │    │    │    │    │  API/WebSocket
Phase 5 │    │    │    │    │████████│    │    │    │    │    │    │    │  Mobile Foundation
Phase 6 │    │    │    │    │    │████████│    │    │    │    │    │    │  Mobile UI
Phase 7 │    │    │    │    │    │    │████████│    │    │    │    │    │  On-Device ML
Phase 8 │    │    │    │    │    │    │    │████████│    │    │    │    │  Integration
Phase 9 │    │    │    │    │    │    │    │    │████│    │    │    │    │  Alerts
Phase 10│    │    │    │    │    │    │    │    │████████│    │    │    │  Testing
Phase 11│    │    │    │    │    │    │    │    │    │    │████│    │    │  Optimization
Phase 12│    │    │    │    │    │    │    │    │    │    │    │████████│  Deployment
        │    │    │    │    │    │    │    │    │    │    │    │    │    │
        ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼    ▼
       M1   M2        M3        M4        M5        M6        M7   M8   M9
```

### 1.2 Milestone Summary

| Milestone | Week | Deliverable | Claimed | Honest | Key Gap |
|-----------|------|-------------|---------|--------|---------|
| M1 | 1 | Project structure & dev environment ready | ✅ Done | **Done** | — |
| M2 | 2 | Backend skeleton with basic API | ✅ Done | **Done** | — |
| M3 | 4 | ML pipeline processing audio end-to-end | ✅ Done | **95%** | Pipeline runs, persists to DB ✅, classifier fine-tuned ✅ (F1=0.932), RVFM bridge ✅. FP rate on safe=28% needs improvement. |
| M4 | 6 | Mobile app capturing & streaming audio | ✅ Done | **Done** | Audio streams on physical device. Architecture weak. |
| M5 | 8 | On-device ML working offline | ✅ Done | **Done** | sherpa-onnx Whisper tiny + keyword classifier. Offline threat detection works. (S22-S24) |
| M6 | 10 | Full integration complete | ✅ Done | **95%** | Happy path works E2E. DB persistence ✅, RVFM wired ✅, Llama classifier ✅, hybrid path ✅, offline ✅. Remaining: network transition handling. |
| M7 | 11 | All tests passing | 🔄 60% | **60%** | 299 tests (216 backend + 83 mobile). No E2E integration tests. Manual testing plan created (docs/TESTING-PLAN.md). |
| M8 | 12 | Performance targets met | 🔄 50% | **50%** | Latency ~4.5s (Llama adds 2.3s but eliminates FP). Whisper thread pool ✅. VRAM ~5GB. Battery/memory untested. |
| M9 | 14 | Production release | ❌ Not started | **0%** | — |

### 1.3 Reality-Based Execution Order (Session 10)

> **Added Feb 10, 2026:** The phases below (0-12) remain the structural roadmap. However, the linear phase ordering doesn't match what the codebase actually needs. This section defines the ACTUAL execution order based on dependency analysis and gap severity.

**Why the original order is wrong:** Phase 8 (Integration) is claimed at 75%, but the pipeline doesn't persist data. Phase 9 (Alerts) depends on threat data being stored — it isn't. Building features on top of broken foundations compounds debt.

| Tier | What | Est. | Status | Phases Affected |
|------|------|------|--------|-----------------|
| **TIER 1** | Fix broken backend bridges | 3-4d | **✅ DONE (Session 11)** | P2, P3, P4, P8 |
| | 1. Pipeline → DB persistence | 0.5d | ✅ Done | |
| | 2. RVFM enrollment bridge | 1d | ✅ Done | |
| | 3. Whisper → thread pool | 0.5d | ✅ Done | |
| | 4. JWT auth | 1d | ✅ Done | |
| | 5. Alembic migrations | 0.5d | ✅ Done | |
| **TIER 2** | HingRoBERTa fine-tuning | 5-7d | **✅ DONE (Session 12)** — F1-macro=0.932 | P2 |
| **TIER 3** | Mobile hardening | 3-4d | **✅ DONE (Session 14)** — Riverpod, 6 screens, auth guard | P5, P6 |
| **TIER 4** | Alert system + testing | 5d | **✅ DONE (Session 16)** — Notifications, auto-escalation, 111 tests | P9, P10 |
| **TIER 5** | On-device ML + FP fix + Security | 4 weeks | **✅ DONE (Sessions 19-25)** | P7, P11 (partial), Auth |

### 1.4 Work Streams

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PARALLEL WORK STREAMS                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  STREAM A: Backend Development                                              │
│  ─────────────────────────────                                              │
│  [Setup]→[Core]→[ML Pipeline]→[RVFM]→[API]→[Integration]→[Deploy]         │
│                                                                             │
│  STREAM B: Mobile Development                                               │
│  ─────────────────────────────                                              │
│  [Setup]→[Foundation]→[UI]→[On-Device ML]→[Integration]→[Deploy]          │
│                                                                             │
│  STREAM C: ML/Model Development                                             │
│  ─────────────────────────────                                              │
│  [Model Selection]→[Training/Fine-tuning]→[Export]→[Optimization]         │
│                                                                             │
│  STREAM D: DevOps/Infrastructure                                            │
│  ─────────────────────────────                                              │
│  [Setup]→[CI/CD]→[Monitoring]→[Staging]→[Production]                      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Phase 0: Project Setup & Infrastructure ✅ COMPLETE

**Duration:** Week 1 (5 days)
**Goal:** Establish project foundation, development environment, and tooling
**Status:** ✅ Complete

### 2.1 Tasks

#### 2.1.1 Repository Setup
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P0-001 | Create GitHub repository (SafeRide-v2) | 0.5 day | None |
| P0-002 | Setup branch protection rules | 0.5 day | P0-001 |
| P0-003 | Create .gitignore for Python/Flutter/models | 0.5 day | P0-001 |
| P0-004 | Setup Git LFS for model weights | 0.5 day | P0-001 |
| P0-005 | Create README.md with setup instructions | 0.5 day | P0-001 |

#### 2.1.2 Project Structure
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P0-006 | Create monorepo folder structure | 0.5 day | P0-001 |
| P0-007 | Setup backend/ Python project (pyproject.toml) | 0.5 day | P0-006 |
| P0-008 | Setup mobile/ Flutter project | 0.5 day | P0-006 |
| P0-009 | Setup models/ directory structure | 0.5 day | P0-006 |
| P0-010 | Setup docs/ with architecture document | 0.5 day | P0-006 |

#### 2.1.3 Development Environment
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P0-011 | Create Python virtual environment (conda/venv) | 0.5 day | P0-007 |
| P0-012 | Install core Python dependencies | 0.5 day | P0-011 |
| P0-013 | Setup Flutter SDK and dependencies | 0.5 day | P0-008 |
| P0-014 | Configure IDE settings (VS Code/Android Studio) | 0.5 day | P0-012, P0-013 |
| P0-015 | Setup pre-commit hooks (black, isort, flake8) | 0.5 day | P0-012 |

#### 2.1.4 Docker & Infrastructure
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P0-016 | Create Dockerfile for backend | 0.5 day | P0-012 |
| P0-017 | Create docker-compose.yml (dev environment) | 0.5 day | P0-016 |
| P0-018 | Setup Redis container (for development) | 0.25 day | P0-017 |
| P0-019 | Setup PostgreSQL container (for development) | 0.25 day | P0-017 |
| P0-020 | Create .env.example with all config variables | 0.5 day | P0-017 |

#### 2.1.5 CI/CD Foundation
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P0-021 | Create GitHub Actions workflow for backend tests | 0.5 day | P0-007 |
| P0-022 | Create GitHub Actions workflow for mobile tests | 0.5 day | P0-008 |
| P0-023 | Setup code coverage reporting | 0.5 day | P0-021 |

### 2.2 Deliverables
- [x] GitHub repository with proper structure
- [x] Working development environment
- [x] Docker compose for local development
- [x] CI/CD pipelines (basic)
- [x] Documentation structure

### 2.3 Acceptance Criteria
- [x] `docker-compose up` starts all services
- [x] Backend tests can run locally and in CI
- [x] Flutter app builds for Android and iOS
- [x] All team members can clone and setup in < 30 minutes

---

## 3. Phase 1: Backend Core Development ✅ COMPLETE

**Duration:** Weeks 1-2 (7 days)
**Goal:** Build the foundational backend structure with core utilities
**Status:** ✅ Complete

### 3.1 Tasks

#### 3.1.1 Core Module (`backend/src/core/`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P1-001 | Implement config.py (Settings with Pydantic) | 0.5 day | P0-007 |
| P1-002 | Implement logging.py (structured logging) | 0.5 day | P0-007 |
| P1-003 | Implement types.py (dataclasses, enums) | 0.5 day | P0-007 |
| P1-004 | Implement exceptions.py (custom exceptions) | 0.25 day | P0-007 |
| P1-005 | Write unit tests for core module | 0.5 day | P1-001 to P1-004 |

#### 3.1.2 Database Layer
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P1-006 | Setup SQLAlchemy models (Ride, User, Alert) | 1 day | P1-001 |
| P1-007 | Create Alembic migrations | 0.5 day | P1-006 |
| P1-008 | Implement database connection pool | 0.5 day | P1-006 |
| P1-009 | Write database integration tests | 0.5 day | P1-006 to P1-008 |

#### 3.1.3 Redis Integration
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P1-010 | Implement Redis client wrapper | 0.5 day | P1-001 |
| P1-011 | Create session state management | 0.5 day | P1-010 |
| P1-012 | Implement pub/sub for real-time events | 0.5 day | P1-010 |

#### 3.1.4 Service Layer Foundation
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P1-013 | Create base service class | 0.25 day | P1-001 |
| P1-014 | Implement RideService (CRUD operations) | 0.5 day | P1-006, P1-013 |
| P1-015 | Implement UserService | 0.5 day | P1-006, P1-013 |
| P1-016 | Write service unit tests | 0.5 day | P1-014, P1-015 |

### 3.2 Deliverables
- [x] Core utilities (config, logging, types)
- [x] Database models and migrations
- [ ] Redis integration (deferred - not critical for MVP)
- [x] Basic service layer
- [x] Unit tests with >80% coverage

### 3.3 Acceptance Criteria
- [x] All unit tests passing (36 tests)
- [x] Database migrations run successfully
- [ ] Redis pub/sub working (deferred)
- [x] Code coverage > 80% (core module)

---

## 4. Phase 2: ML Pipeline Integration — ✅ HONEST: 95% COMPLETE

**Duration:** Weeks 2-3 (7 days)
**Goal:** Integrate all ML models into the async processing pipeline
**Status:** ✅ All 3 critical gaps from Session 10 audit resolved: (1) Pipeline → DB persistence working (Session 11), (2) HingRoBERTa-Mixed threat classifier fine-tuned — F1-macro=0.932, 6 categories, multi-label with per-category thresholds (Session 12), (3) Whisper moved to thread pool executor — no longer blocks event loop (Session 11). Remaining gap: FP rate on safe text = 28% (target <15%), needs more safe-class training data or threshold tuning.

### 4.1 Tasks

#### 4.1.1 Model Wrappers (`backend/src/models/`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P2-001 | Create base model interface (ABC) | 0.25 day | P1-003 |
| P2-002 | Implement TEN VAD wrapper | 1 day | P2-001 |
| P2-003 | Implement RNNoise wrapper | 0.5 day | P2-001 |
| P2-004 | Implement Whisper Small wrapper | 1 day | P2-001 |
| P2-005 | Implement HingRoBERTa threat classifier wrapper | 1 day | P2-001 |
| P2-006 | Write unit tests for each model wrapper | 1 day | P2-002 to P2-005 |

#### 4.1.2 Model Download & Management
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P2-007 | Create model download script | 0.5 day | P2-002 to P2-005 |
| P2-008 | Implement model caching mechanism | 0.5 day | P2-007 |
| P2-009 | Create model version management | 0.5 day | P2-007 |

#### 4.1.3 Pipeline Stages (`backend/src/pipeline/stages/`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P2-010 | Implement NoiseReductionStage | 0.5 day | P2-003 |
| P2-011 | Implement VADStage | 0.5 day | P2-002 |
| P2-012 | Implement ASRStage | 0.5 day | P2-004 |
| P2-013 | Implement ClassificationStage | 0.5 day | P2-005 |
| P2-014 | Write integration tests for stages | 0.5 day | P2-010 to P2-013 |

#### 4.1.4 Pipeline Orchestrator
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P2-015 | Implement async queue system | 0.5 day | P1-001 |
| P2-016 | Implement PipelineOrchestrator class | 1 day | P2-010 to P2-013, P2-015 |
| P2-017 | Add parallel execution for RVFM + ASR | 0.5 day | P2-016 |
| P2-018 | Implement pipeline metrics collection | 0.5 day | P2-016 |
| P2-019 | Write end-to-end pipeline tests | 0.5 day | P2-016 |

### 4.2 Deliverables
- [x] All model wrappers (VAD, RNNoise, Whisper, HingRoBERTa)
- [x] Model download and caching (auto-download on first use)
- [x] Pipeline stages
- [x] Async pipeline orchestrator
- [x] Fine-tuned threat classifier (F1-macro=0.932, 6 categories)
- [x] Pipeline → DB persistence (TranscriptLog + ThreatLog)
- [x] Whisper thread pool (non-blocking async inference)
- [ ] Integration tests (pending - need audio samples)

### 4.3 Acceptance Criteria
- [x] Audio file processes through entire pipeline
- [x] Correct threat classification output (F1-macro=0.932)
- [x] Latency < 2 seconds for 5-second audio (~950ms achieved, classifier adds ~12ms)
- [x] GPU memory usage optimized
- [x] Pipeline results persist to database
- [ ] FP rate on safe text < 15% (currently 28% — needs improvement)

---

## 5. Phase 3: RVFM Implementation — ✅ HONEST: 70% COMPLETE

**Duration:** Week 3 (5 days)
**Goal:** Implement the Real-time Voice Fingerprint Matching system
**Status:** ✅ Core functionality working (Session 11): Model loads, embeddings extract, enrollment API stores to DB, AND bridge code now loads enrolled speaker embeddings into pipeline RVFM stage on ride start. Speaker identification returns correct roles (driver/passenger) for enrolled speakers. Remaining gaps: No Redis caching of embeddings (loaded from DB each ride start), no multi-session enrollment (re-enroll each ride), no speaker change detection mid-ride.

### 5.1 Tasks

#### 5.1.1 Speaker Encoder
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P3-001 | Download ECAPA-TDNN model (SpeechBrain) | 0.25 day | P2-001 |
| P3-002 | Implement ECAPA-TDNN wrapper | 0.5 day | P3-001 |
| P3-003 | Create embedding extraction function | 0.5 day | P3-002 |
| P3-004 | Optimize for GPU inference | 0.5 day | P3-003 |
| P3-005 | Write unit tests for encoder | 0.5 day | P3-003 |

#### 5.1.2 Fingerprint Management
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P3-006 | Design fingerprint storage schema | 0.25 day | P3-003 |
| P3-007 | Implement FingerprintStore class | 0.5 day | P3-006 |
| P3-008 | Add enrollment logic (3-5 sec audio) | 0.5 day | P3-007 |
| P3-009 | Implement fingerprint persistence (Redis) | 0.5 day | P3-007, P1-010 |

#### 5.1.3 Real-time Matching
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P3-010 | Implement cosine similarity matching | 0.25 day | P3-003 |
| P3-011 | Create SpeakerIdentifier class | 0.5 day | P3-010 |
| P3-012 | Handle unknown speaker detection | 0.25 day | P3-011 |
| P3-013 | Implement confidence thresholding | 0.25 day | P3-011 |
| P3-014 | Write unit tests for matching | 0.5 day | P3-011 |

#### 5.1.4 RVFM Pipeline Stage
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P3-015 | Implement RVFMStage | 0.5 day | P3-011 |
| P3-016 | Integrate into pipeline (parallel with ASR) | 0.5 day | P3-015, P2-017 |
| P3-017 | Write integration tests | 0.5 day | P3-016 |

### 5.2 Deliverables
- [x] ECAPA-TDNN speaker encoder
- [x] Fingerprint storage and management
- [x] Real-time speaker matching
- [x] RVFM pipeline stage
- [x] Tests demonstrating 30-50ms latency (~40ms achieved)
- [x] Enrollment bridge — loads DB enrollments into pipeline on ride start (Session 11)

### 5.3 Acceptance Criteria
- [x] Enrollment works with 3-5 seconds of audio
- [x] Speaker identification accuracy > 95% (2-speaker scenario)
- [x] Matching latency < 50ms (~40ms achieved)
- [x] Unknown speaker detection works

---

## 6. Phase 4: API & WebSocket Development ✅ COMPLETE

**Duration:** Weeks 3-4 (7 days)
**Goal:** Build complete API layer with WebSocket support
**Status:** ✅ Complete - Ready for Testing

### 6.1 Tasks

#### 6.1.1 FastAPI Setup (`backend/src/api/`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P4-001 | Create FastAPI application factory | 0.5 day | P1-001 |
| P4-002 | Setup CORS middleware | 0.25 day | P4-001 |
| P4-003 | Setup authentication middleware (JWT) | 0.5 day | P4-001 |
| P4-004 | Setup error handling middleware | 0.25 day | P4-001 |
| P4-005 | Setup request logging middleware | 0.25 day | P4-001 |

#### 6.1.2 REST Endpoints - Rides
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P4-006 | Implement POST /api/rides (create) | 0.5 day | P1-014, P4-001 |
| P4-007 | Implement GET /api/rides/{id} (read) | 0.25 day | P4-006 |
| P4-008 | Implement PUT /api/rides/{id} (update) | 0.25 day | P4-006 |
| P4-009 | Implement DELETE /api/rides/{id} (end) | 0.25 day | P4-006 |
| P4-010 | Implement GET /api/rides (list) | 0.25 day | P4-006 |

#### 6.1.3 REST Endpoints - Enrollment
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P4-011 | Implement POST /api/rides/{id}/enroll | 0.5 day | P3-008, P4-006 |
| P4-012 | Implement GET /api/rides/{id}/speakers | 0.25 day | P4-011 |
| P4-013 | Handle audio upload (base64/multipart) | 0.5 day | P4-011 |

#### 6.1.4 REST Endpoints - Alerts
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P4-014 | Implement POST /api/rides/{id}/alert | 0.5 day | P4-006 |
| P4-015 | Implement PUT /api/rides/{id}/alert/cancel | 0.25 day | P4-014 |
| P4-016 | Implement GET /api/rides/{id}/alerts | 0.25 day | P4-014 |

#### 6.1.5 WebSocket Implementation
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P4-017 | Implement WebSocket connection handler | 0.5 day | P4-001 |
| P4-018 | Implement audio stream receiver | 0.5 day | P4-017 |
| P4-019 | Connect WebSocket to pipeline | 0.5 day | P4-018, P2-016 |
| P4-020 | Implement result broadcaster | 0.5 day | P4-019 |
| P4-021 | Handle connection lifecycle (connect/disconnect) | 0.5 day | P4-017 |
| P4-022 | Implement reconnection handling | 0.5 day | P4-021 |

#### 6.1.6 API Documentation & Testing
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P4-023 | Configure OpenAPI/Swagger documentation | 0.25 day | P4-006 to P4-016 |
| P4-024 | Write API integration tests | 1 day | P4-006 to P4-022 |
| P4-025 | Create Postman collection | 0.5 day | P4-023 |

### 6.2 Deliverables
- [x] Complete REST API
- [x] WebSocket audio streaming
- [x] API documentation (Swagger) - auto-generated
- [ ] Postman collection (optional)
- [ ] Integration tests (pending)

### 6.3 Acceptance Criteria
- [x] All REST endpoints working
- [x] WebSocket streams audio in real-time
- [x] Pipeline results sent back via WebSocket
- [x] Authentication working (Google Sign-In + JWT, Session 25)
- [x] API documentation accessible at /docs

---

## 7. Phase 5: Mobile App Foundation ✅ COMPLETE

**Duration:** Weeks 5-6 (7 days)
**Goal:** Setup Flutter project with core architecture
**Status:** ✅ Complete (Flutter 3.38.9, tested on physical device via ADB reverse)

### 7.1 Tasks

#### 7.1.1 Project Setup
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P5-001 | Initialize Flutter project | 0.25 day | P0-008 |
| P5-002 | Setup folder structure (clean architecture) | 0.5 day | P5-001 |
| P5-003 | Configure Android settings (minSdk, permissions) | 0.5 day | P5-001 |
| P5-004 | Configure iOS settings (permissions, capabilities) | 0.5 day | P5-001 |
| P5-005 | Setup app icons and splash screen | 0.5 day | P5-001 |

#### 7.1.2 Core Dependencies
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P5-006 | Add and configure Riverpod (state management) | 0.5 day | P5-001 |
| P5-007 | Add and configure go_router (navigation) | 0.5 day | P5-001 |
| P5-008 | Add and configure dio (HTTP client) | 0.25 day | P5-001 |
| P5-009 | Add and configure web_socket_channel | 0.25 day | P5-001 |
| P5-010 | Add and configure flutter_secure_storage | 0.25 day | P5-001 |

#### 7.1.3 Core Layer (`lib/core/`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P5-011 | Implement app configuration | 0.5 day | P5-006 |
| P5-012 | Implement dependency injection setup | 0.5 day | P5-006 |
| P5-013 | Implement routing configuration | 0.5 day | P5-007 |
| P5-014 | Implement theme (colors, typography) | 0.5 day | P5-001 |
| P5-015 | Create common widgets library | 0.5 day | P5-014 |

#### 7.1.4 Data Layer (`lib/data/`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P5-016 | Define data models (Ride, Alert, User) | 0.5 day | P5-001 |
| P5-017 | Implement API client (REST) | 0.5 day | P5-008 |
| P5-018 | Implement WebSocket client | 0.5 day | P5-009 |
| P5-019 | Implement local storage repository | 0.5 day | P5-010 |
| P5-020 | Write unit tests for data layer | 0.5 day | P5-016 to P5-019 |

#### 7.1.5 Audio Service
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P5-021 | Add flutter_sound or record package | 0.25 day | P5-001 |
| P5-022 | Implement AudioCaptureService | 1 day | P5-021 |
| P5-023 | Configure audio format (16kHz, mono, 16-bit) | 0.5 day | P5-022 |
| P5-024 | Implement audio streaming to WebSocket | 0.5 day | P5-022, P5-018 |
| P5-025 | Handle background audio capture | 0.5 day | P5-022 |
| P5-026 | Write tests for audio service | 0.5 day | P5-022 |

### 7.2 Deliverables
- [x] Flutter project (Riverpod state management, auth guard — Tier 3 Session 14)
- [x] Core dependencies configured (flutter_riverpod added; unused deps cleanup deferred)
- [x] API and WebSocket clients (error parsing + exponential backoff added Session 14)
- [x] Audio capture service
- [x] Widget test (LoginScreen + ProviderScope)

### 7.3 Acceptance Criteria
- [x] App builds on Android (tested on Xiaomi 21091116AI via ADB reverse)
- [x] Audio capture works (continuous streaming on physical device)
- [x] Can connect to backend WebSocket
- [x] Audio streams to server successfully

---

## 8. Phase 6: Mobile UI Development — ✅ 75% COMPLETE (Tier 3)

**Duration:** Weeks 6-7 (7 days)
**Goal:** Build all mobile UI screens and flows
**Status:** ✅ 6 screens built (S14-S25). LoginScreen (Google Sign-In), HomeScreen (model download), RideScreen, AlertScreen, EnrollmentScreen, SettingsScreen (speech model download/delete). All use Riverpod.

### 8.1 Tasks

#### 8.1.1 Authentication Screens
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P6-001 | Design login screen UI | 0.5 day | P5-015 |
| P6-002 | Implement login screen | 0.5 day | P6-001 |
| P6-003 | Design registration screen UI | 0.5 day | P5-015 |
| P6-004 | Implement registration screen | 0.5 day | P6-003 |
| P6-005 | Implement authentication flow | 0.5 day | P6-002, P6-004 |

#### 8.1.2 Home Screen
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P6-006 | Design home screen UI | 0.5 day | P5-015 |
| P6-007 | Implement home screen | 0.5 day | P6-006 |
| P6-008 | Add "Start Ride" button | 0.25 day | P6-007 |
| P6-009 | Add ride history section | 0.5 day | P6-007 |

#### 8.1.3 Ride Setup Screen
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P6-010 | Design ride setup screen UI | 0.5 day | P5-015 |
| P6-011 | Implement ride setup form | 0.5 day | P6-010 |
| P6-012 | Implement voice enrollment UI | 0.5 day | P6-011, P5-022 |
| P6-013 | Add recording indicator and waveform | 0.5 day | P6-012 |
| P6-014 | Implement emergency contacts picker | 0.5 day | P6-011 |

#### 8.1.4 Active Ride Screen
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P6-015 | Design active ride screen UI | 0.5 day | P5-015 |
| P6-016 | Implement threat level indicator (traffic light) | 0.5 day | P6-015 |
| P6-017 | Implement live transcript display | 0.5 day | P6-015 |
| P6-018 | Implement SOS button | 0.5 day | P6-015 |
| P6-019 | Add ride duration timer | 0.25 day | P6-015 |
| P6-020 | Implement "End Ride" flow | 0.5 day | P6-015 |

#### 8.1.5 Alert Screen
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P6-021 | Design alert screen UI (red warning) | 0.5 day | P5-015 |
| P6-022 | Implement countdown timer | 0.5 day | P6-021 |
| P6-023 | Implement "I'm Safe" button | 0.25 day | P6-021 |
| P6-024 | Implement "Alert Now" button | 0.25 day | P6-021 |
| P6-025 | Add haptic feedback and alarm sound | 0.5 day | P6-021 |

#### 8.1.6 Settings Screen
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P6-026 | Design settings screen UI | 0.5 day | P5-015 |
| P6-027 | Implement emergency contacts management | 0.5 day | P6-026 |
| P6-028 | Implement notification preferences | 0.5 day | P6-026 |
| P6-029 | Implement account settings | 0.5 day | P6-026 |

### 8.2 Deliverables
- [x] 6 UI screens implemented (Login, Home, Ride, Alert, Enrollment, Settings)
- [x] Navigation flow complete (auth guard → Login or Home → Ride → Alert)
- [x] Authentication working (Google Sign-In → JWT → FlutterSecureStorage)
- [x] Voice enrollment UI (5s recording → base64 → API)
- [x] Alert UI with 10s countdown + auto-escalation + GPS SOS
- [ ] Ride history detail screen
- [ ] Emergency contacts picker
- [ ] Haptic feedback and alarm sound on alerts

### 8.3 Acceptance Criteria
- [x] Navigation works correctly (tested: Login→Home→Ride→Alert→back)
- [x] Forms validate properly (login form, vehicle info dialog)
- [ ] UI responsive on different screen sizes (tested on 1 device only)
- [ ] All screens match design specs (no formal design — functional prototype)

---

## 9. Phase 7: On-Device ML Integration — ✅ COMPLETE (Sessions 22-24)

**Duration:** Weeks 7-8 (7 days)
**Goal:** Integrate ML models for offline processing
**Status:** ✅ Complete. sherpa-onnx Whisper tiny int8 (~104MB, downloaded on first run) for on-device ASR. Silero VAD for speech segmentation. Keyword classifier for offline threat detection. Model download service with progress/cancel/delete. Hybrid transcript path sends mobile transcripts to server.

### 9.1 Tasks

#### 9.1.1 Model Export
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P7-001 | Export TEN VAD to ONNX | 0.5 day | P2-002 |
| P7-002 | Export RNNoise to ONNX | 0.5 day | P2-003 |
| P7-003 | Export keyword spotter to TFLite | 1 day | - |
| P7-004 | Export audio classifier to TFLite | 1 day | - |
| P7-005 | Optimize models for mobile (quantization) | 1 day | P7-001 to P7-004 |

#### 9.1.2 ML Runtime Setup
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P7-006 | Add onnxruntime_flutter package | 0.25 day | P5-001 |
| P7-007 | Add tflite_flutter package | 0.25 day | P5-001 |
| P7-008 | Configure native build settings | 0.5 day | P7-006, P7-007 |
| P7-009 | Test model loading on Android | 0.5 day | P7-008 |
| P7-010 | Test model loading on iOS | 0.5 day | P7-008 |

#### 9.1.3 On-Device Pipeline (`lib/services/ml_service.dart`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P7-011 | Implement VAD inference | 0.5 day | P7-001, P7-009 |
| P7-012 | Implement noise reduction inference | 0.5 day | P7-002, P7-009 |
| P7-013 | Implement keyword spotting inference | 0.5 day | P7-003, P7-009 |
| P7-014 | Implement audio classification inference | 0.5 day | P7-004, P7-009 |
| P7-015 | Create OnDevicePipeline orchestrator | 1 day | P7-011 to P7-014 |

#### 9.1.4 Offline Alert Logic
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P7-016 | Implement offline threat detection | 0.5 day | P7-015 |
| P7-017 | Implement local alert trigger | 0.5 day | P7-016 |
| P7-018 | Queue events for when back online | 0.5 day | P7-016 |
| P7-019 | Write integration tests | 0.5 day | P7-015 to P7-018 |

### 9.2 Deliverables
- [x] sherpa-onnx Whisper tiny int8 models (downloaded on first run, ~104MB)
- [x] sherpa-onnx integration (OfflineRecognizer + VoiceActivityDetector)
- [x] On-device ML pipeline (sherpa_service → offline_pipeline → keyword_classifier)
- [x] Offline threat detection (keyword matching on sherpa-onnx transcripts)
- [x] 56 tests (29 sherpa_service + 27 offline_pipeline)

### 9.3 Acceptance Criteria
- [x] Models load on Android (iOS not tested)
- [x] Inference runs within latency targets (< 2s for Whisper tiny)
- [x] Offline detection triggers local notifications
- [ ] Battery usage acceptable — NOT YET MEASURED

---

## 10. Phase 8: Mobile-Backend Integration — ✅ HONEST: 95% COMPLETE

**Duration:** Weeks 8-9 (7 days)
**Goal:** Full integration between mobile app and backend
**Status:** ✅ 95% — Full E2E flow works: Google Sign-In → ride → audio streaming → server pipeline (Llama classifier) → threat alerts. Hybrid transcript path (S24): mobile sherpa-onnx → server Llama. RVFM wired E2E (S23): enrolled speakers identified. Offline mode (S22): sherpa-onnx + keyword classifier. Remaining: network transition handling (WiFi ↔ mobile data).

### 10.1 Tasks

#### 10.1.1 API Integration
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P8-001 | Integrate ride creation API | 0.5 day | P5-017, P4-006 |
| P8-002 | Integrate enrollment API | 0.5 day | P5-017, P4-011 |
| P8-003 | Integrate alert API | 0.5 day | P5-017, P4-014 |
| P8-004 | Handle API errors gracefully | 0.5 day | P8-001 to P8-003 |
| P8-005 | Implement retry logic | 0.5 day | P8-004 |

#### 10.1.2 WebSocket Integration
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P8-006 | Connect audio stream to WebSocket | 0.5 day | P5-024, P4-019 |
| P8-007 | Handle transcript messages | 0.5 day | P8-006 |
| P8-008 | Handle threat alert messages | 0.5 day | P8-006 |
| P8-009 | Implement reconnection on disconnect | 0.5 day | P8-006 |
| P8-010 | Handle network transitions (WiFi/Mobile) | 0.5 day | P8-009 |

#### 10.1.3 Hybrid Online/Offline Logic
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P8-011 | Detect online/offline status | 0.5 day | P5-001 |
| P8-012 | Switch between on-device and server processing | 0.5 day | P8-011, P7-015 |
| P8-013 | Sync queued events when back online | 0.5 day | P7-018, P8-011 |
| P8-014 | Handle partial connectivity | 0.5 day | P8-012 |

#### 10.1.4 End-to-End Testing
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P8-015 | Test complete ride flow | 1 day | P8-001 to P8-014 |
| P8-016 | Test offline scenario | 0.5 day | P8-012 |
| P8-017 | Test reconnection scenario | 0.5 day | P8-009 |
| P8-018 | Test alert flow end-to-end | 0.5 day | P8-003, P8-008 |

### 10.2 Deliverables
- [x] Complete API integration (ride, enrollment, alert, auth)
- [x] Real-time WebSocket communication (audio streaming + result broadcast)
- [ ] Hybrid online/offline logic (depends on Phase 7)
- [ ] End-to-end tested flows (manual testing done, no automated E2E tests)

### 10.3 Acceptance Criteria
- [x] Complete ride works end-to-end (physical device, Feb 6-23)
- [x] Transcripts appear in real-time
- [x] Alerts trigger correctly (SOS + pipeline threat alerts)
- [ ] Offline mode works (depends on Phase 7)
- [ ] Reconnection seamless (basic retry exists, no network transition handling)

---

## 11. Phase 9: Alert System & Emergency Services — ✅ COMPLETE (Session 16, ~85%)

**Duration:** Week 9 (5 days) → **Actual: completed in Session 16 (Feb 24, 2026)**
**Goal:** Implement complete alert and notification system
**Status:** ✅ Pluggable notification backends (console + Twilio + FCM), emergency contacts API, auto-escalation with cancellation, mobile local notifications. SMS/push backends built but need API keys.

### 11.1 Tasks

#### 11.1.1 Notification Backend Architecture (`backend/src/services/notification/`)
| Task ID | Task | Status |
|---------|------|--------|
| P9-001 | NotificationBackend ABC + NotificationResult dataclass | ✅ Done |
| P9-002 | ConsoleNotificationBackend (dev/test, logs everything) | ✅ Done |
| P9-003 | TwilioSMSBackend (graceful degradation when unconfigured) | ✅ Done |
| P9-004 | FCMBackend (graceful degradation when unconfigured) | ✅ Done |
| P9-005 | NotificationService orchestrator (fetches contacts, dispatches, tracks) | ✅ Done |

#### 11.1.2 Emergency Contact Management (`backend/src/api/emergency_contacts.py`)
| Task ID | Task | Status |
|---------|------|--------|
| P9-006 | GET /api/v1/users/me/emergency-contacts | ✅ Done |
| P9-007 | PUT /api/v1/users/me/emergency-contacts (max 5, E.164 phone) | ✅ Done |
| P9-008 | DELETE /api/v1/users/me/emergency-contacts | ✅ Done |

#### 11.1.3 Alert Flow Integration
| Task ID | Task | Status |
|---------|------|--------|
| P9-009 | Wire notifications into trigger_alert (HIGH+ threats) | ✅ Done |
| P9-010 | Wire notifications into escalate_alert | ✅ Done |
| P9-011 | Wire notifications into pipeline threat detection (dedup) | ✅ Done |
| P9-012 | Auto-escalation countdown (30s asyncio task, cancellable) | ✅ Done |

#### 11.1.4 Mobile Alert Handling
| Task ID | Task | Status |
|---------|------|--------|
| P9-013 | flutter_local_notifications initialization | ✅ Done |
| P9-014 | High-priority Android channel with vibration pattern | ✅ Done |
| P9-015 | Show notification on threat_alert WS message (filter LOW/SAFE) | ✅ Done |

#### 11.1.5 Not Completed (deferred)
| Task ID | Task | Status |
|---------|------|--------|
| P9-016 | Emergency services API integration (India 112) | ❌ Deferred — requires legal/compliance review |
| P9-017 | Evidence package for authorities | ❌ Deferred to deployment phase |
| P9-018 | Location sharing with alert notification | ❌ Deferred — GPS captured at SOS trigger, not sent in notification yet |

### 11.2 Deliverables
- [x] Pluggable notification backend architecture
- [x] Console + Twilio + FCM backends
- [x] Emergency contacts CRUD API
- [x] Auto-escalation with cancellation
- [x] Mobile local notifications on threats
- [ ] ~~Emergency services integration~~ — Deferred
- [ ] ~~Evidence packaging~~ — Deferred

### 11.3 Acceptance Criteria
- [x] Alerts trigger notifications (console backend verified, SMS/push need API keys)
- [x] Emergency contacts stored and retrievable via API
- [x] Auto-escalation works with 30s countdown
- [x] Alert can be cancelled (cancels escalation task)
- [ ] Emergency contacts receive SMS — Backend ready, needs Twilio API keys
- [ ] Location shared with alert — GPS captured but not included in notification message yet

---

## 12. Phase 10: Testing & Quality Assurance — ✅ 70% COMPLETE (Session 25)

**Duration:** Weeks 9-10 (7 days) → **Actual: completed in Session 16 (Feb 24, 2026)**
**Goal:** Comprehensive testing at all levels
**Status:** ✅ 299 tests passing (216 backend + 83 mobile). Backend: auth endpoints (61 tests), core, services, notification, websocket auth. Mobile: AlertScreen, RideScreen, LoginScreen widget tests + sherpa_service (29) + offline_pipeline (27). Comprehensive manual testing plan created (docs/TESTING-PLAN.md). No E2E tests, no load tests.

### 12.1 Tasks

#### 12.1.1 Backend Testing — ✅ 216 Tests
| Task ID | Task | Status | Tests |
|---------|------|--------|-------|
| P10-001 | Test infrastructure (conftest.py, fixtures, in-memory SQLite) | ✅ Done | — |
| P10-002 | Core module tests (settings, enums, types, exceptions) | ✅ Done (pre-existing) | 36 |
| P10-003 | Service layer tests (RideService, SpeakerService) | ✅ Done | 18 |
| P10-004 | Rides API endpoint tests | ✅ Done | 11 |
| P10-005 | Alerts API endpoint tests | ✅ Done | 11 |
| P10-006 | Speakers API endpoint tests | ✅ Done | 8 |
| P10-007 | Auth dependency tests | ✅ Done | 5 |
| P10-008 | Notification service tests | ✅ Done | 11 |
| P10-008a | WebSocket auth tests (S18) | ✅ Done | 13 |
| P10-008b | Auth endpoint tests (S25) | ✅ Done | 21 |
| P10-008c | Auth integration tests (S25) | ✅ Done | 40 |
| P10-008d | Music filter tests (S23) | ✅ Done | Various |
| P10-009 | WebSocket load testing | ❌ Not done | — |
| P10-010 | Pipeline performance tests | ❌ Not done | — |

#### 12.1.2 Mobile Testing — ✅ 83 Tests
| Task ID | Task | Status | Tests |
|---------|------|--------|-------|
| P10-011 | LoginScreen widget test (pre-existing) | ✅ Done | 1 |
| P10-012 | AlertScreen widget tests | ✅ Done | 4 |
| P10-013 | RideScreen widget tests | ✅ Done | 6 |
| P10-013a | sherpa-onnx service tests (S22) | ✅ Done | 29 |
| P10-013b | Offline pipeline tests (S22) | ✅ Done | 27 |
| P10-013c | Vosk service tests (S19, deprecated) | ✅ Done | 10 |
| P10-014 | Flutter integration tests | ❌ Not done | — |
| P10-015 | iOS testing | ❌ Not done (no iOS device) | — |

#### 12.1.3 Not Completed (deferred)
| Task ID | Task | Status |
|---------|------|--------|
| P10-016 | E2E test: Normal ride completion | ❌ Deferred |
| P10-017 | E2E test: Threat detection and alert | ❌ Deferred |
| P10-018 | E2E test: Offline scenario | ❌ Deferred |
| P10-019 | API security audit | ❌ Deferred |
| P10-020 | Pipeline/models test coverage (currently 0%) | ❌ Deferred — needs mock ML models |

### 12.2 Deliverables
- [x] Backend test suite (216 tests, pytest-asyncio)
- [x] Mobile test suite (83 tests — widget + service tests)
- [x] Manual testing plan (docs/TESTING-PLAN.md — 80+ test cases, 6 layers)
- [ ] ~~Security audit report~~ — Deferred
- [ ] ~~E2E test suite~~ — Deferred

### 12.3 Acceptance Criteria
- [ ] Backend coverage > 80% — **Actual: 36%** (pipeline/models at 0%, need mock ML)
- [ ] Mobile coverage > 70% — **Partial** (critical screens tested, no service tests)
- [ ] All E2E tests passing — **Not started**
- [x] No critical blocking bugs — All 111 tests green
- [x] Core business logic tested (rides, alerts, speakers, auth, notifications)

---

## 13. Phase 11: Performance Optimization — ❌ NOT STARTED (0%)

**Duration:** Week 11 (5 days)
**Goal:** Meet all performance targets

### 13.1 Tasks

#### 13.1.1 Backend Optimization
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P11-001 | Profile pipeline latency | 0.5 day | P10-004 |
| P11-002 | Optimize model loading (lazy load) | 0.5 day | P11-001 |
| P11-003 | Optimize GPU memory usage | 0.5 day | P11-001 |
| P11-004 | Tune async queue sizes | 0.25 day | P11-001 |
| P11-005 | Implement model batching | 0.5 day | P11-001 |

#### 13.1.2 Mobile Optimization
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P11-006 | Profile battery usage | 0.5 day | P10-008 |
| P11-007 | Optimize audio capture buffer | 0.5 day | P11-006 |
| P11-008 | Optimize ML inference frequency | 0.5 day | P11-006 |
| P11-009 | Reduce app binary size | 0.5 day | P7-005 |
| P11-010 | Optimize memory usage | 0.5 day | P11-006 |

#### 13.1.3 Network Optimization
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P11-011 | Optimize WebSocket message size | 0.25 day | P8-006 |
| P11-012 | Implement audio compression | 0.5 day | P11-011 |
| P11-013 | Tune reconnection backoff | 0.25 day | P8-009 |

#### 13.1.4 Threat Classifier Optimization (Added Session 13)

> **Context:** Manual testing (Session 13) confirmed the model overfits on synthetic categories and has a 28% FP rate on safe text. The model is stable for MVP but needs the following improvements before production.

**Problem Summary:**
- 3/6 categories (sexual_harassment, intimidation, kidnapping) trained exclusively on synthetic data — model memorizes templates
- Novel phrasings not in training set trigger false positives (e.g. "ye konsa rasta hai?" → kidnapping)
- FP rate 28% on safe text (target <15%)
- Train-val loss gap 0.08-0.09 in folds 2+3 indicates overfitting

| Task ID | Task | Duration | Dependencies | Priority |
|---------|------|----------|--------------|----------|
| P11-014 | **Source real data for 3 synthetic-only categories** — scrape/annotate real sexual_harassment, intimidation, kidnapping samples from Hindi abuse datasets, news articles, ride-sharing incident reports | 2-3 days | None | HIGH |
| P11-015 | **Add diverse safe ride conversation data** — collect/generate casual Hindi/Hinglish ride dialogues (greetings, navigation, small talk, payment) to reduce FP rate | 1-2 days | None | HIGH |
| P11-016 | **Threshold tuning** — raise verbal_abuse threshold from 0.40 to 0.50-0.60, re-evaluate FP/recall tradeoff across all categories | 0.5 day | P11-014 | MEDIUM |
| P11-017 | **Post-processing: consecutive detection requirement** — require 2+ consecutive threat classifications within a sliding window before triggering an alert (reduces spurious single-utterance FPs) | 0.5 day | None | MEDIUM |
| P11-018 | **Data augmentation** — apply paraphrasing (back-translation hi→en→hi), synonym replacement, and sentence shuffling to synthetic samples to reduce template memorization | 1 day | P11-014 | MEDIUM |
| P11-019 | **Retrain with real data** — retrain HingRoBERTa with enriched dataset (real + augmented synthetic), re-run 5-fold CV, compare to current baseline (F1=0.916 CV, 0.932 test) | 1-2 days | P11-014, P11-015 |  HIGH |
| P11-020 | **Upgrade PyTorch to 2.6+** — unblocks MuRIL, mDeBERTa, IndicBERT (currently blocked by CVE-2025-32434 on .bin format). Re-run model comparison with all 5 candidates | 0.5 day | Torch 2.6 CUDA release | LOW |
| P11-021 | **ONNX export for inference optimization** — export final model to ONNX for faster CPU inference and potential on-device deployment | 0.5 day | P11-019 | LOW |

**Acceptance Criteria for Classifier Optimization:**
- [ ] FP rate on safe text < 15% (currently 28%)
- [ ] All 6 categories have >= 50 real test samples
- [ ] F1-macro >= 0.90 on real-only test set (currently 0.370 due to 0-support categories)
- [ ] Novel phrasings not in training data classified correctly (manual spot-check)
- [ ] Train-val loss gap < 0.05 across all CV folds

### 13.2 Deliverables
- [ ] Performance benchmark report
- [ ] Optimized backend (< 2s latency)
- [ ] Optimized mobile (< 5% battery/hour)
- [ ] Network optimization
- [ ] Retrained threat classifier with real data for all 6 categories
- [ ] FP rate < 15% on safe text

### 13.3 Acceptance Criteria
- [ ] End-to-end latency < 2 seconds
- [ ] Mobile battery < 5%/hour
- [ ] App size < 50MB
- [ ] Memory usage < 200MB
- [ ] Classifier FP rate < 15%
- [ ] All 6 threat categories validated on real data

---

## 14. Phase 12: Deployment & Release — ❌ NOT STARTED (0%)

**Duration:** Weeks 12-14 (10 days)
**Goal:** Deploy to production and release apps

### 14.1 Tasks

#### 14.1.1 Backend Deployment
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P12-001 | Setup production infrastructure (AWS/GCP) | 1 day | P0-017 |
| P12-002 | Configure Kubernetes cluster | 1 day | P12-001 |
| P12-003 | Setup production database | 0.5 day | P12-001 |
| P12-004 | Setup production Redis | 0.5 day | P12-001 |
| P12-005 | Configure SSL/TLS certificates | 0.5 day | P12-001 |
| P12-006 | Setup monitoring (Prometheus/Grafana) | 0.5 day | P12-002 |
| P12-007 | Setup logging (ELK) | 0.5 day | P12-002 |
| P12-008 | Deploy backend to staging | 0.5 day | P12-002 to P12-007 |
| P12-009 | Run staging tests | 0.5 day | P12-008 |
| P12-010 | Deploy backend to production | 0.5 day | P12-009 |

#### 14.1.2 Mobile Release - Android
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P12-011 | Setup Google Play Console | 0.5 day | - |
| P12-012 | Create release signing key | 0.25 day | P12-011 |
| P12-013 | Prepare store listing (screenshots, description) | 1 day | P12-011 |
| P12-014 | Build release APK/AAB | 0.5 day | P12-012 |
| P12-015 | Submit to internal testing | 0.5 day | P12-014 |
| P12-016 | Run internal testing | 1 day | P12-015 |
| P12-017 | Submit to closed beta | 0.5 day | P12-016 |
| P12-018 | Run closed beta | 2 days | P12-017 |
| P12-019 | Submit for production review | 0.5 day | P12-018 |
| P12-020 | Publish to Play Store | 0.5 day | P12-019 |

#### 14.1.3 Mobile Release - iOS
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P12-021 | Setup Apple Developer account | 0.5 day | - |
| P12-022 | Create App Store Connect listing | 0.5 day | P12-021 |
| P12-023 | Create release certificates and profiles | 0.5 day | P12-021 |
| P12-024 | Prepare App Store listing | 1 day | P12-022 |
| P12-025 | Build release IPA | 0.5 day | P12-023 |
| P12-026 | Submit to TestFlight | 0.5 day | P12-025 |
| P12-027 | Run TestFlight beta | 2 days | P12-026 |
| P12-028 | Submit for App Store review | 0.5 day | P12-027 |
| P12-029 | Publish to App Store | 0.5 day | P12-028 |

#### 14.1.4 Post-Launch
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P12-030 | Monitor production metrics | Ongoing | P12-010 |
| P12-031 | Setup alerting for errors | 0.5 day | P12-006 |
| P12-032 | Create runbook for incidents | 0.5 day | P12-010 |
| P12-033 | Plan v2.1 based on feedback | 1 day | P12-020, P12-029 |

### 14.2 Deliverables
- [ ] Production backend deployed
- [ ] Android app on Play Store
- [ ] iOS app on App Store
- [ ] Monitoring dashboards
- [ ] Incident runbook

### 14.3 Acceptance Criteria
- [ ] Backend handles 1000 concurrent rides
- [ ] Apps approved by stores
- [ ] No critical issues in first week
- [ ] Monitoring alerts working

---

## 15. Phase 13: Adversarial Testing & Hardening — ❌ NOT STARTED (0%)

> **Added Session 22 (Feb 27, 2026):** Device testing revealed that 202 unit tests gave a false sense of confidence. Tests were written to confirm the code does what it was designed to do — they don't attempt to break it. This phase rewrites and expands the test suite with an adversarial mindset: every test should try to make the system fail, expose edge cases, and simulate real-world abuse.

**Duration:** 1-2 Weeks (7-10 days)
**Goal:** Replace confirmation-biased tests with adversarial tests that actively try to break every layer of the system
**Dependencies:** All development phases complete (Phases 0-12)
**Trigger:** Execute this phase AFTER all feature development is done, BEFORE Play Store submission

### 15.1 Problem Statement

Current test suite (202 tests) has these weaknesses:
- **Confirmation bias**: Tests verify happy paths, not failure modes
- **No integration tests**: 134 backend + 68 mobile unit tests, zero E2E
- **Device gap**: 27 offline pipeline tests pass but offline mode is broken on device (S22)
- **No adversarial inputs**: No malformed audio, no garbage WebSocket frames, no concurrent abuse
- **No real-world scenarios**: No background noise, no music, no multi-speaker, no network flapping

### 15.2 Tasks

#### 15.2.1 Backend Adversarial Tests
| Task ID | Task | Est. | Priority |
|---------|------|------|----------|
| P13-001 | **Pipeline stress tests**: Feed garbage audio (silence, white noise, music-only, clipped audio, wrong sample rate) through full pipeline. Verify no crashes, reasonable outputs. | 0.5d | HIGH |
| P13-002 | **Classifier adversarial inputs**: Feed edge-case text (empty string, single char, 10K chars, mixed scripts, emoji-only, URL spam, repeated words). Verify no crashes, SAFE default. | 0.5d | HIGH |
| P13-003 | **WebSocket abuse tests**: Rapid connect/disconnect, oversized frames, malformed JSON, binary garbage, auth token replay, expired tokens, concurrent connections from same user. | 0.5d | HIGH |
| P13-004 | **API fuzzing**: Invalid ride IDs, negative pagination, SQL injection attempts in query params, XSS in text fields, missing required fields, extra unknown fields. | 0.5d | HIGH |
| P13-005 | **Race condition tests**: Concurrent ride start/end, parallel WebSocket connections to same ride, simultaneous alert creation, DB transaction conflicts. | 0.5d | MEDIUM |
| P13-006 | **Resource exhaustion tests**: Memory leak under sustained audio streaming (1hr+), connection pool exhaustion, file handle leaks, Ollama timeout/crash recovery. | 0.5d | MEDIUM |
| P13-007 | **Llama classifier failure modes**: Ollama down, Ollama slow (>10s), malformed JSON response, empty response, model not loaded. Verify graceful fallback. | 0.5d | HIGH |
| P13-008 | **Auth boundary tests**: Token at exact expiry, token 1ms past expiry, token with wrong signing key, token with tampered payload, token with valid signature but revoked user. | 0.25d | MEDIUM |

#### 15.2.2 Mobile Adversarial Tests
| Task ID | Task | Est. | Priority |
|---------|------|------|----------|
| P13-009 | **Offline pipeline device test**: Actually run Vosk/sherpa-onnx on device, feed real audio, verify keyword classifier fires and results reach UI. Not a mock — real execution. | 0.5d | CRITICAL |
| P13-010 | **Network transition tests**: Start ride online → kill network → verify offline mode activates → restore network → verify sync. Repeat 10x rapidly. | 0.5d | HIGH |
| P13-011 | **Audio edge cases on device**: Bluetooth audio playing, phone call interruption mid-ride, microphone permission revoked mid-ride, app backgrounded, screen locked. | 0.5d | HIGH |
| P13-012 | **UI state corruption tests**: Rapid button tapping (End Ride x10), rotate screen during ride, back-button during alert countdown, kill app during SOS, open app from notification. | 0.5d | HIGH |
| P13-013 | **Memory/battery profiling**: Run ride for 30min+, monitor memory growth, battery drain. Verify no unbounded growth in transcript list, audio buffers, or WS message queue. | 0.5d | MEDIUM |
| P13-014 | **WebSocket reconnection stress**: Force-close WS every 5s for 2min. Verify: no duplicate events, no lost events, no UI freezes, reconnection count matches. | 0.25d | MEDIUM |

#### 15.2.3 End-to-End Integration Tests
| Task ID | Task | Est. | Priority |
|---------|------|------|----------|
| P13-015 | **E2E: Normal ride lifecycle**: Start ride → stream 60s of safe Hindi audio → end ride → verify DB has transcripts, no alerts, ride status=completed. | 0.5d | CRITICAL |
| P13-016 | **E2E: Threat detection → alert → SOS**: Start ride → stream threatening Hindi audio → verify alert fires within 5s → verify countdown → trigger SOS → verify notification sent + DB record. | 0.5d | CRITICAL |
| P13-017 | **E2E: Offline → online sync**: Start ride → disconnect backend → speak for 30s → reconnect → verify all offline events sync to server within 10s. | 0.5d | HIGH |
| P13-018 | **E2E: Music rejection**: Play Bollywood music near phone during ride → verify NO false threat alerts for 5min continuous playback. | 0.5d | HIGH |
| P13-019 | **E2E: Multi-speaker**: Two people speaking (safe conversation) → verify RVFM distinguishes speakers → verify no false alerts from overlapping speech. | 0.5d | MEDIUM |
| P13-020 | **E2E: Long ride soak test**: Run ride for 30min with mixed audio (conversation + silence + music + background noise). Verify: no memory leaks, no crashes, no false alerts, transcripts are reasonable. | 1d | HIGH |

#### 15.2.4 Security Penetration Tests
| Task ID | Task | Est. | Priority |
|---------|------|------|----------|
| P13-021 | **WS ride hijacking**: Attempt to connect to another user's ride WebSocket. Verify rejection. | 0.25d | CRITICAL |
| P13-022 | **Rate limit bypass**: Attempt to circumvent rate limiting via header spoofing, connection pooling, distributed IPs. | 0.25d | HIGH |
| P13-023 | **Token manipulation**: Forge, tamper, replay auth tokens. Verify all rejected. | 0.25d | HIGH |
| P13-024 | **Input injection audit**: SQL injection, NoSQL injection, command injection, path traversal across all API endpoints. | 0.5d | HIGH |

### 15.3 Test Philosophy

Each test in this phase must follow these rules:
1. **Try to break it** — if the test always passes, it's not testing anything
2. **Real inputs, not mocks** — use actual audio files, actual network drops, actual device hardware where possible
3. **Measure, don't assert-only** — capture latency, memory, CPU alongside pass/fail
4. **Document failure modes** — when the system DOES fail, document how it fails and whether the failure is graceful
5. **No `@skip` allowed** — if a test can't run, fix the underlying issue or delete the test

### 15.4 Deliverables
- [ ] Adversarial backend test suite (P13-001 to P13-008) — target: 80+ new tests
- [ ] Adversarial mobile test suite (P13-009 to P13-014) — target: 40+ new tests
- [ ] E2E integration test suite (P13-015 to P13-020) — target: 6 scenarios, all passing on device
- [ ] Security penetration test report (P13-021 to P13-024)
- [ ] Test coverage report: backend >70%, mobile >60%
- [ ] Known failure modes document: every discovered break point with severity + mitigation

### 15.5 Acceptance Criteria
- [ ] Zero crashes from any adversarial input (graceful degradation for all)
- [ ] All 6 E2E scenarios pass on physical device
- [ ] No security test succeeds in bypassing auth/authorization
- [ ] Memory stable over 30min soak test (no unbounded growth)
- [ ] Offline → online sync loses zero events
- [ ] Music plays for 5min with zero false threat alerts

### 15.6 Estimated Effort
- **Backend adversarial**: 3-4 days (P13-001 to P13-008)
- **Mobile adversarial**: 2-3 days (P13-009 to P13-014)
- **E2E integration**: 3-4 days (P13-015 to P13-020)
- **Security pen test**: 1-2 days (P13-021 to P13-024)
- **Total**: 9-13 days (~2 weeks)

---

## 16. Dependencies & Critical Path

### 15.1 Dependency Graph

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         CRITICAL PATH ANALYSIS                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  CRITICAL PATH (longest dependency chain):                                  │
│  ─────────────────────────────────────────                                  │
│                                                                             │
│  P0 Setup                                                                   │
│      │                                                                      │
│      ▼                                                                      │
│  P1 Backend Core ──────────────────────────────────────────┐               │
│      │                                                      │               │
│      ▼                                                      │               │
│  P2 ML Pipeline                                             │               │
│      │                                                      │               │
│      ├──────────────────────┐                              │               │
│      ▼                      ▼                              │               │
│  P3 RVFM              P4 API/WebSocket                     │               │
│      │                      │                              │               │
│      └──────────┬───────────┘                              │               │
│                 │                                           │               │
│                 ▼                                           ▼               │
│           P8 Integration ◄────────────────────────── P5-P7 Mobile         │
│                 │                                                           │
│                 ▼                                                           │
│           P9 Alerts                                                         │
│                 │                                                           │
│                 ▼                                                           │
│           P10 Testing                                                       │
│                 │                                                           │
│                 ▼                                                           │
│           P11 Optimization                                                  │
│                 │                                                           │
│                 ▼                                                           │
│           P12 Deployment                                                    │
│                                                                             │
│  CRITICAL PATH DURATION: ~12 weeks                                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 15.2 Parallel Work Opportunities

| Parallel Track A | Parallel Track B | Sync Point |
|------------------|------------------|------------|
| P1: Backend Core | P5: Mobile Foundation | P8: Integration |
| P2: ML Pipeline | P6: Mobile UI | P8: Integration |
| P3: RVFM | P7: On-Device ML | P8: Integration |
| P4: API/WebSocket | P7: On-Device ML | P8: Integration |

### 15.3 Key Dependencies

| Task | Depends On | Blocks |
|------|------------|--------|
| P2: ML Pipeline | P1: Backend Core | P3, P4 |
| P4: API/WebSocket | P2: ML Pipeline | P8: Integration |
| P7: On-Device ML | P5: Mobile Foundation | P8: Integration |
| P8: Integration | P4, P7 | P9, P10 |
| P12: Deployment | P10, P11 | Release |

---

## 16. Risk Assessment & Mitigation

### 16.1 Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| TEN VAD not mature enough | Medium | High | Have Silero VAD as fallback |
| Whisper Hindi accuracy insufficient | Low | High | Test early; consider fine-tuning |
| ECAPA-TDNN speaker ID accuracy | Medium | Medium | Tune thresholds; collect test data |
| Mobile ML inference too slow | Medium | High | Use simpler models; tune frame rate |
| WebSocket connection drops | Medium | Medium | Robust reconnection logic |
| App store rejection | Low | High | Follow guidelines carefully |

### 16.2 Resource Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Developer availability | Medium | High | Document thoroughly; cross-train |
| GPU resource constraints | Low | Medium | Cloud GPU fallback |
| Third-party API changes | Low | Medium | Abstract integrations |

### 16.3 Schedule Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| ML model integration delays | Medium | High | Start model work early |
| iOS/Android platform issues | Medium | Medium | Test on devices early |
| App store review delays | Medium | Medium | Submit early; have buffer |

---

## 17. Resource Requirements

### 17.1 Development Team

| Role | Count | Responsibilities |
|------|-------|------------------|
| Backend Developer | 1-2 | Phases 1-4, 9 |
| Mobile Developer | 1-2 | Phases 5-8 |
| ML Engineer | 1 | Phases 2-3, 7 |
| DevOps Engineer | 0.5 | Phases 0, 12 |
| QA Engineer | 0.5 | Phase 10 |

### 17.2 Infrastructure

| Resource | Specification | Purpose |
|----------|---------------|---------|
| Development Server | 8 cores, 32GB RAM, RTX 3080+ | ML development |
| Staging Server | 4 cores, 16GB RAM, GPU | Staging environment |
| Production Server | 8+ cores, 32GB RAM, A10G | Production |
| CI/CD | GitHub Actions | Automation |

### 17.3 Accounts & Services

| Service | Purpose | Phase Needed |
|---------|---------|--------------|
| GitHub | Repository | P0 |
| Google Play Console | Android release | P12 |
| Apple Developer | iOS release | P12 |
| Firebase | Push notifications | P9 |
| Twilio/AWS SNS | SMS alerts | P9 |
| AWS/GCP | Cloud hosting | P12 |

---

## 18. Milestones & Deliverables Summary

### 18.1 Milestone Details

| ID | Milestone | Week | Key Deliverables | Success Criteria |
|----|-----------|------|------------------|------------------|
| M1 | Project Setup Complete | 1 | Repo, env, Docker | `docker-compose up` works |
| M2 | Backend Skeleton | 2 | Core APIs, DB | Basic CRUD works |
| M3 | ML Pipeline Working | 4 | End-to-end audio processing | Audio → Threat classification |
| M4 | Mobile Foundation | 6 | Audio capture, WebSocket | Streams to server |
| M5 | On-Device ML | 8 | Offline detection | Works without internet |
| M6 | Full Integration | 10 | Complete flow | E2E tests pass |
| M7 | QA Complete | 11 | All tests passing | Coverage targets met |
| M8 | Performance Met | 12 | Optimized system | <2s latency, <5% battery |
| M9 | Production Release | 14 | Live apps | Users can download |

### 18.2 Phase Summary Table

| Phase | Name | Duration | Key Output |
|-------|------|----------|------------|
| 0 | Setup | 5 days | Project foundation |
| 1 | Backend Core | 7 days | Core utilities, DB, services |
| 2 | ML Pipeline | 7 days | Model wrappers, pipeline |
| 3 | RVFM | 5 days | Speaker identification |
| 4 | API/WebSocket | 7 days | Complete API |
| 5 | Mobile Foundation | 7 days | Flutter core, audio |
| 6 | Mobile UI | 7 days | All screens |
| 7 | On-Device ML | 7 days | Offline ML |
| 8 | Integration | 7 days | Mobile ↔ Backend |
| 9 | Alerts | 5 days | Notification system |
| 10 | Testing | 7 days | QA complete |
| 11 | Optimization | 5 days | Performance targets |
| 12 | Deployment | 10 days | Production release |

### 18.3 Go/No-Go Checkpoints

| Checkpoint | Week | Criteria | Decision Maker |
|------------|------|----------|----------------|
| Architecture Review | 2 | Design approved | Tech Lead |
| ML Feasibility | 4 | Latency < 3s achieved | ML Engineer |
| Mobile Feasibility | 6 | Audio streaming works | Mobile Lead |
| Integration Review | 9 | E2E flow works | Tech Lead |
| Launch Readiness | 12 | All tests pass, no P1 bugs | Product Owner |

---

## Appendix A: Task ID Reference

All task IDs follow the format: `P{phase}-{number}`

- P0-XXX: Phase 0 (Setup)
- P1-XXX: Phase 1 (Backend Core)
- P2-XXX: Phase 2 (ML Pipeline)
- P3-XXX: Phase 3 (RVFM)
- P4-XXX: Phase 4 (API/WebSocket)
- P5-XXX: Phase 5 (Mobile Foundation)
- P6-XXX: Phase 6 (Mobile UI)
- P7-XXX: Phase 7 (On-Device ML)
- P8-XXX: Phase 8 (Integration)
- P9-XXX: Phase 9 (Alerts)
- P10-XXX: Phase 10 (Testing)
- P11-XXX: Phase 11 (Optimization)
- P12-XXX: Phase 12 (Deployment)

---

## Appendix B: Definition of Done

### For Code Tasks
- [ ] Code written and self-reviewed
- [ ] Unit tests written and passing
- [ ] Code reviewed by peer
- [ ] Documentation updated
- [ ] No linting errors
- [ ] Merged to main branch

### For Feature Tasks
- [ ] All code tasks complete
- [ ] Integration tests passing
- [ ] Tested on target platforms
- [ ] Product owner approved
- [ ] Release notes written

### For Milestones
- [ ] All feature tasks complete
- [ ] All tests passing
- [ ] No P1 or P2 bugs open
- [ ] Documentation complete
- [ ] Demo to stakeholders successful

---

## Architecture Overhaul (Sessions 19-20+, Feb 26, 2026)

> **Added post-Session 20.** This section describes a major architecture change that supersedes parts of the original phases above.

### Problem
The HingRoBERTa BERT classifier (Phase 2/11) had catastrophic false positives on normal Hindi ride conversation. "कहा पर जाना है आपको" (Where do you want to go?) was classified as CRITICAL verbal_abuse with 0.987 confidence. Despite 5 layers of FP mitigation, the fundamental BERT pattern-matching approach could not understand conversational context.

### Solution: 6-Phase Architecture Overhaul

```
BEFORE:
  Mobile ──(raw audio via WS)──> Server: VAD → Whisper → RVFM → BERT → Alert

AFTER (target):
  Mobile: sherpa-onnx ASR ──(transcript + audio via WS)──> Server: RVFM + Llama 3.2 → Alert
  Offline: sherpa-onnx ASR → Keyword Classifier → Alert (no server needed)
```

| Phase | Status | What | Rollback |
|-------|--------|------|----------|
| **1: Llama Classifier** | ✅ **DONE (S20)** | Llama 3.2 3B via Ollama replaces BERT. 12/12 Hindi test phrases correct. ~2.3s inference. | `CLASSIFIER_BACKEND=hingbert` |
| **2: Dual Evaluation** | ⏭️ **SKIPPED** | User manually testing both classifiers. | — |
| **3: sherpa-onnx ASR** | ✅ **DONE (S22)** | Replaced Vosk with sherpa-onnx on mobile. Whisper tiny int8 (~104MB download). 56 new tests. | Revert pubspec + offline_pipeline + service_providers |
| **4: Hybrid Path** | ✅ **DONE (S24)** | Mobile sends transcript + audio. Server uses client transcript for Llama (saves Whisper inference), audio for RVFM. | `TRANSCRIPT_SOURCE=server` |
| **5: Lazy-load Whisper** | ✅ **DONE (S24)** | Whisper lazy-loaded — only loads when TRANSCRIPT_SOURCE includes "server". Default: "both" (hybrid). Saves ~3GB VRAM when client-only. | `TRANSCRIPT_SOURCE=server` loads Whisper |
| **6: Polish** | ⬜ Pending | Speaker change detection, UI polish, performance tuning. | — |
| **7: Real Auth** | ✅ **DONE (S25)** | Google Sign-In + JWT. All dev bypasses removed. 61 auth tests. Refresh token rotation. | — |

### Config Toggles (all in `.env`)
- `CLASSIFIER_BACKEND`: `hingbert` (default) / `llama` / `dual`
- `LLAMA_MODEL_NAME`: `saferide-llama:latest`
- `OLLAMA_URL`: `http://localhost:11434`
- `TRANSCRIPT_SOURCE`: `server` / `client` / `both` (Phase 4)
- `ENABLE_SERVER_ASR`: `true` / `false` (Phase 5)

### VRAM Budget (RTX 4070, 12GB)
| Phase | Models Loaded | VRAM |
|-------|--------------|------|
| Current (Phases 1-5 done) | Whisper (3G, lazy) + Llama (2G) + ECAPA (0.3G) + Silero (0.05G) | ~5.3 GB (with Whisper) / ~2.3 GB (client-only) |
| Client-only mode | Llama (2G) + ECAPA (0.3G) + Silero (0.05G) | ~2.3 GB |

### Key Files (Architecture Overhaul)
| File | Purpose |
|------|---------|
| `backend/src/models/llama_classifier.py` | Llama 3.2 3B classifier via Ollama HTTP API |
| `backend/models/llama/Modelfile` | Ollama model definition |
| `backend/models/llama/llama-3.2-3b-instruct-q4_k_m.gguf` | Model weights (~2GB) |
| `backend/src/core/config.py` | Config toggles for classifier backend |
| `backend/src/pipeline/stages.py` | ClassificationStage backend selection |
| `mobile/lib/services/sherpa_service.dart` | ✅ sherpa-onnx Whisper tiny + Silero VAD wrapper (S22) |
| `mobile/lib/services/model_download_service.dart` | ✅ Model download with progress/cancel/integrity check (S22) |
| `mobile/lib/services/vosk_service.dart` | Deprecated — replaced by sherpa_service (S22) |
| `backend/src/api/auth.py` | ✅ Google Sign-In + JWT endpoints (S25) |

---

*This implementation plan is a living document and should be updated as the project progresses.*
*Last updated: February 27, 2026 (Session 25 — All development complete. Entering manual testing phase. See docs/TESTING-PLAN.md for test checklist.)*
