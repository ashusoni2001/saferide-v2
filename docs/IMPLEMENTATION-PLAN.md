# SafeRide v2 - Implementation Plan

> **Version:** 1.2
> **Date:** February 6, 2026
> **Status:** Backend Complete (Phases 0-4) | Mobile Foundation Complete (Phase 5) | Integration 75% (Phase 8) | On-Device ML Not Started (Phase 7)
> **Total Estimated Duration:** 12-14 Weeks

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
15. [Dependencies & Critical Path](#15-dependencies--critical-path)
16. [Risk Assessment & Mitigation](#16-risk-assessment--mitigation)
17. [Resource Requirements](#17-resource-requirements)
18. [Milestones & Deliverables Summary](#18-milestones--deliverables-summary)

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

| Milestone | Week | Deliverable | Status |
|-----------|------|-------------|--------|
| M1 | 1 | Project structure & dev environment ready | ✅ Done |
| M2 | 2 | Backend skeleton with basic API | ✅ Done |
| M3 | 4 | ML pipeline processing audio end-to-end | ✅ Done (~950ms latency) |
| M4 | 6 | Mobile app capturing & streaming audio | ✅ Done (physical device, Feb 6) |
| M5 | 8 | On-device ML working offline | ❌ Not started (Phase 7) |
| M6 | 10 | Full integration complete | 🔄 75% (no offline, no persistence) |
| M7 | 11 | All tests passing | 🔄 30% (basic tests only) |
| M8 | 12 | Performance targets met | ❌ Not started |
| M9 | 14 | Production release | ❌ Not started |

### 1.3 Work Streams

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

## 4. Phase 2: ML Pipeline Integration ✅ COMPLETE

**Duration:** Weeks 2-3 (7 days)
**Goal:** Integrate all ML models into the async processing pipeline
**Status:** ✅ Complete

### 4.1 Tasks

#### 4.1.1 Model Wrappers (`backend/src/models/`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P2-001 | Create base model interface (ABC) | 0.25 day | P1-003 |
| P2-002 | Implement TEN VAD wrapper | 1 day | P2-001 |
| P2-003 | Implement RNNoise wrapper | 0.5 day | P2-001 |
| P2-004 | Implement Whisper Small wrapper | 1 day | P2-001 |
| P2-005 | Implement HingBERT/ONNX wrapper | 1 day | P2-001 |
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
- [x] All model wrappers (VAD, RNNoise, Whisper, HingBERT)
- [x] Model download and caching (auto-download on first use)
- [x] Pipeline stages
- [x] Async pipeline orchestrator
- [ ] Integration tests (pending - need audio samples)

### 4.3 Acceptance Criteria
- [x] Audio file processes through entire pipeline
- [x] Correct threat classification output
- [x] Latency < 2 seconds for 5-second audio (~950ms achieved)
- [x] GPU memory usage optimized

---

## 5. Phase 3: RVFM Implementation ✅ COMPLETE

**Duration:** Week 3 (5 days)
**Goal:** Implement the Real-time Voice Fingerprint Matching system
**Status:** ✅ Complete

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
- [x] Authentication working (JWT placeholder, dev bypass)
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
- [ ] Flutter project with clean architecture
- [ ] Core dependencies configured
- [ ] API and WebSocket clients
- [ ] Audio capture service
- [ ] Unit tests

### 7.3 Acceptance Criteria
- [ ] App builds on Android and iOS
- [ ] Audio capture works
- [ ] Can connect to backend WebSocket
- [ ] Audio streams to server successfully

---

## 8. Phase 6: Mobile UI Development — 🔄 50% COMPLETE

**Duration:** Weeks 6-7 (7 days)
**Goal:** Build all mobile UI screens and flows
**Status:** 🔄 Partial — Home + Ride screens working, Auth/Settings/Alert screens empty. No state management (raw setState).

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
- [ ] All UI screens implemented
- [ ] Navigation flow complete
- [ ] Authentication working
- [ ] Voice enrollment UI
- [ ] Alert UI with countdown

### 8.3 Acceptance Criteria
- [ ] All screens match design specs
- [ ] Navigation works correctly
- [ ] Forms validate properly
- [ ] UI is responsive on different screen sizes

---

## 9. Phase 7: On-Device ML Integration — ❌ NOT STARTED (0%)

**Duration:** Weeks 7-8 (7 days)
**Goal:** Integrate ML models for offline processing
**Status:** ❌ Not started. All ML processing is server-side. No ONNX/TFLite exports, no on-device inference, no offline capability.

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
- [ ] Exported and optimized models
- [ ] ONNX and TFLite integration
- [ ] On-device ML pipeline
- [ ] Offline threat detection
- [ ] Integration tests

### 9.3 Acceptance Criteria
- [ ] All models load on Android and iOS
- [ ] Inference runs within latency targets
- [ ] Offline detection triggers alerts
- [ ] Battery usage acceptable (< 5%/hour)

---

## 10. Phase 8: Mobile-Backend Integration — 🔄 75% COMPLETE

**Duration:** Weeks 8-9 (7 days)
**Goal:** Full integration between mobile app and backend
**Status:** 🔄 75% — Full pipeline proven on physical device (Feb 6). API integration, WebSocket streaming, transcript/threat display all working. Missing: offline logic (depends on Phase 7), network transition handling, transcript/threat DB persistence.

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
- [ ] Complete API integration
- [ ] Real-time WebSocket communication
- [ ] Hybrid online/offline logic
- [ ] End-to-end tested flows

### 10.3 Acceptance Criteria
- [ ] Complete ride works end-to-end
- [ ] Transcripts appear in real-time
- [ ] Alerts trigger correctly
- [ ] Offline mode works
- [ ] Reconnection seamless

---

## 11. Phase 9: Alert System & Emergency Services — ❌ NOT STARTED (0%)

**Duration:** Week 9 (5 days)
**Goal:** Implement complete alert and notification system
**Status:** ❌ Not started. Manual SOS triggers DB alert, but no SMS, no push notifications, no emergency services integration, no auto-escalation.

### 11.1 Tasks

#### 11.1.1 Alert Service (`backend/src/services/alert_service.py`)
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P9-001 | Implement AlertManager class | 0.5 day | P1-013 |
| P9-002 | Implement alert escalation logic | 0.5 day | P9-001 |
| P9-003 | Implement auto-alert countdown | 0.5 day | P9-001 |
| P9-004 | Implement alert cancellation | 0.25 day | P9-001 |

#### 11.1.2 Notification Service
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P9-005 | Setup Firebase Cloud Messaging (FCM) | 0.5 day | P5-001 |
| P9-006 | Implement push notification sender | 0.5 day | P9-005 |
| P9-007 | Implement SMS notification (Twilio/AWS SNS) | 0.5 day | P9-001 |
| P9-008 | Notify emergency contacts | 0.5 day | P9-007 |

#### 11.1.3 Emergency Services Integration
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P9-009 | Research emergency services APIs (India) | 0.5 day | - |
| P9-010 | Implement emergency call trigger | 0.5 day | P9-009 |
| P9-011 | Implement location sharing | 0.5 day | P5-001 |
| P9-012 | Create evidence package for authorities | 0.5 day | P9-011 |

#### 11.1.4 Mobile Alert Handling
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P9-013 | Implement local notifications | 0.5 day | P5-001 |
| P9-014 | Implement alarm sound and vibration | 0.5 day | P6-025 |
| P9-015 | Implement alert screen navigation | 0.5 day | P6-021, P9-013 |

### 11.2 Deliverables
- [ ] Alert management system
- [ ] Push notifications
- [ ] SMS notifications
- [ ] Emergency services integration
- [ ] Evidence packaging

### 11.3 Acceptance Criteria
- [ ] Alerts trigger notifications
- [ ] Emergency contacts receive SMS
- [ ] Auto-alert works with countdown
- [ ] Alert can be cancelled
- [ ] Location shared with alert

---

## 12. Phase 10: Testing & Quality Assurance — 🔄 30% COMPLETE

**Duration:** Weeks 9-10 (7 days)
**Goal:** Comprehensive testing at all levels
**Status:** 🔄 30% — Backend has basic core tests (36 passing). Mobile has 1 widget smoke test. No integration tests, no load tests, no security audit.

### 12.1 Tasks

#### 12.1.1 Backend Testing
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P10-001 | Complete unit test coverage (>80%) | 1 day | All backend |
| P10-002 | API integration tests | 1 day | P4-024 |
| P10-003 | WebSocket load testing | 0.5 day | P4-019 |
| P10-004 | Pipeline performance tests | 0.5 day | P2-019 |

#### 12.1.2 Mobile Testing
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P10-005 | Unit tests for services | 1 day | All mobile |
| P10-006 | Widget tests for UI | 1 day | P6-* |
| P10-007 | Integration tests (Flutter) | 1 day | P8-* |
| P10-008 | Test on physical Android devices | 0.5 day | P10-007 |
| P10-009 | Test on physical iOS devices | 0.5 day | P10-007 |

#### 12.1.3 End-to-End Testing
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P10-010 | E2E test: Normal ride completion | 0.5 day | P8-015 |
| P10-011 | E2E test: Threat detection and alert | 0.5 day | P8-018 |
| P10-012 | E2E test: Offline scenario | 0.5 day | P8-016 |
| P10-013 | E2E test: Reconnection scenario | 0.5 day | P8-017 |

#### 12.1.4 Security Testing
| Task ID | Task | Duration | Dependencies |
|---------|------|----------|--------------|
| P10-014 | API security audit | 0.5 day | P4-* |
| P10-015 | Authentication penetration test | 0.5 day | P4-003 |
| P10-016 | Data encryption verification | 0.5 day | All |

### 12.2 Deliverables
- [ ] Test reports for all components
- [ ] Code coverage reports
- [ ] Security audit report
- [ ] Bug list and fixes

### 12.3 Acceptance Criteria
- [ ] Backend coverage > 80%
- [ ] Mobile coverage > 70%
- [ ] All E2E tests passing
- [ ] No critical security issues
- [ ] All P1 bugs fixed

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

### 13.2 Deliverables
- [ ] Performance benchmark report
- [ ] Optimized backend (< 2s latency)
- [ ] Optimized mobile (< 5% battery/hour)
- [ ] Network optimization

### 13.3 Acceptance Criteria
- [ ] End-to-end latency < 2 seconds
- [ ] Mobile battery < 5%/hour
- [ ] App size < 50MB
- [ ] Memory usage < 200MB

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

## 15. Dependencies & Critical Path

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

*This implementation plan is a living document and should be updated as the project progresses.*
