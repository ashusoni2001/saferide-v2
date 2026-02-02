# SafeRide v2 - Technical Architecture Document

> **Version:** 2.1
> **Date:** February 2, 2026
> **Status:** Architecture Finalized + Database Schema Added
> **Authors:** SafeRide Engineering Team

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Project Overview](#2-project-overview)
3. [System Architecture](#3-system-architecture)
4. [Technology Stack](#4-technology-stack)
5. [Component Deep Dive](#5-component-deep-dive)
6. [Real-Time Voice Fingerprint Matching (RVFM)](#6-real-time-voice-fingerprint-matching-rvfm)
7. [Data Flow & Pipeline Architecture](#7-data-flow--pipeline-architecture)
   - 7.4 [Database Schema](#74-database-schema)
8. [API Specification](#8-api-specification)
9. [Mobile Architecture](#9-mobile-architecture)
10. [On-Device vs Server Processing](#10-on-device-vs-server-processing)
11. [Security & Privacy](#11-security--privacy)
12. [Performance Targets](#12-performance-targets)
13. [Project Structure](#13-project-structure)
14. [Development Phases](#14-development-phases)
15. [References & Resources](#15-references--resources)

---

## 1. Executive Summary

### 1.1 What is SafeRide?

SafeRide is a **real-time audio threat detection system** designed to enhance safety for passengers in ride-sharing services, with a primary focus on women's safety in India. The system continuously monitors in-vehicle conversations, detects potential threats through advanced AI/ML models, and can automatically trigger emergency alerts.

### 1.2 Why v2?

SafeRide v1 was a prototype with significant latency issues (10-22 seconds) due to:
- Sequential batch processing
- Oversized ML models (Whisper large-v3)
- Lack of streaming architecture
- No mobile deployment strategy

**SafeRide v2** is a complete architectural redesign focused on:
- **Sub-2-second latency** for threat detection
- **Mobile-first** deployment (iOS & Android)
- **Edge-first processing** (works offline)
- **Real-time streaming** architecture
- **Parallel processing** pipeline

### 1.3 Key Innovations

| Innovation | Description |
|------------|-------------|
| **RVFM** | Real-time Voice Fingerprint Matching - A novel approach to speaker diarization achieving 30-50ms latency vs 3-5 seconds for traditional methods |
| **Hybrid Edge-Cloud** | Critical processing on-device, enhanced analysis on server |
| **Parallel Pipeline** | Async event-driven architecture with concurrent stage processing |
| **Multi-tier Threat Detection** | Keyword spotting → Audio classification → Full NLP analysis |

---

## 2. Project Overview

### 2.1 Problem Statement

Women passengers in ride-sharing services face safety risks including:
- Verbal harassment and threats
- Route deviation to isolated areas
- Physical intimidation
- Lack of evidence in incident reporting

Current solutions rely on manual SOS buttons, which:
- Require conscious action during distress
- May not be accessible during an incident
- Provide no automatic threat detection

### 2.2 Solution

SafeRide provides **passive, continuous monitoring** that:
- Automatically detects threatening language and tone
- Identifies speakers (driver vs passenger)
- Triggers alerts without user intervention
- Works offline in areas with poor connectivity
- Preserves evidence for legal proceedings

### 2.3 Target Users

| User Type | Use Case |
|-----------|----------|
| **Passengers** | Women using ride-sharing services (Uber, Ola, etc.) |
| **Ride-sharing Companies** | Integration into driver/passenger apps |
| **Safety Organizations** | NGOs focused on women's safety |
| **Law Enforcement** | Evidence collection and analysis |

### 2.4 Supported Languages

| Language | Priority | Support Level |
|----------|----------|---------------|
| Hindi | Primary | Full ASR + Threat Detection |
| English | Primary | Full ASR + Threat Detection |
| Hindi-English Code-mixed | Primary | Full ASR + Threat Detection |
| Regional Languages | Future | Planned for v3 |

---

## 3. System Architecture

### 3.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         SAFERIDE v2 ARCHITECTURE                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│    ┌─────────────────────────────────────────────────────────────────┐     │
│    │                      MOBILE APPLICATION                         │     │
│    │                     (Flutter - iOS/Android)                     │     │
│    │                                                                 │     │
│    │  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐   │     │
│    │  │   Audio   │  │  On-Device│  │   Alert   │  │    UI     │   │     │
│    │  │  Capture  │─►│    ML     │─►│  Manager  │─►│  Display  │   │     │
│    │  │           │  │  Pipeline │  │           │  │           │   │     │
│    │  └───────────┘  └─────┬─────┘  └───────────┘  └───────────┘   │     │
│    │                       │                                        │     │
│    │                       │ (When Online)                          │     │
│    │                       ▼                                        │     │
│    │              ┌─────────────────┐                               │     │
│    │              │   WebSocket     │                               │     │
│    │              │    Client       │                               │     │
│    │              └────────┬────────┘                               │     │
│    │                       │                                        │     │
│    └───────────────────────┼────────────────────────────────────────┘     │
│                            │                                               │
│                            │ WSS (Secure WebSocket)                        │
│                            │                                               │
│    ┌───────────────────────┼────────────────────────────────────────┐     │
│    │                       ▼                                        │     │
│    │              ┌─────────────────┐                               │     │
│    │              │   API Gateway   │                               │     │
│    │              │    (FastAPI)    │                               │     │
│    │              └────────┬────────┘                               │     │
│    │                       │                                        │     │
│    │         ┌─────────────┼─────────────┐                         │     │
│    │         ▼             ▼             ▼                         │     │
│    │  ┌───────────┐ ┌───────────┐ ┌───────────┐                   │     │
│    │  │    WS     │ │   REST    │ │   Auth    │                   │     │
│    │  │  Handler  │ │    API    │ │  Service  │                   │     │
│    │  └─────┬─────┘ └───────────┘ └───────────┘                   │     │
│    │        │                                                      │     │
│    │        ▼                                                      │     │
│    │  ┌─────────────────────────────────────────────────────┐     │     │
│    │  │              ASYNC PROCESSING PIPELINE              │     │     │
│    │  │                                                     │     │     │
│    │  │  [RNNoise]─►[TEN VAD]─►[RVFM]─►[Whisper]─►[HingBERT]│     │     │
│    │  │                          │         │          │      │     │     │
│    │  │                          └────┬────┘          │      │     │     │
│    │  │                               │               │      │     │     │
│    │  │                          (Parallel)      (Parallel)  │     │     │
│    │  │                                                     │     │     │
│    │  └─────────────────────────────────────────────────────┘     │     │
│    │                       │                                       │     │
│    │                       ▼                                       │     │
│    │  ┌─────────────────────────────────────────────────────┐     │     │
│    │  │              PERSISTENCE LAYER                      │     │     │
│    │  │                                                     │     │     │
│    │  │  ┌───────────┐  ┌───────────┐  ┌───────────┐       │     │     │
│    │  │  │   Redis   │  │ PostgreSQL│  │   S3/Blob │       │     │     │
│    │  │  │  (State)  │  │ (History) │  │ (Evidence)│       │     │     │
│    │  │  └───────────┘  └───────────┘  └───────────┘       │     │     │
│    │  │                                                     │     │     │
│    │  └─────────────────────────────────────────────────────┘     │     │
│    │                                                              │     │
│    │                       BACKEND SERVER                         │     │
│    └──────────────────────────────────────────────────────────────┘     │
│                                                                         │
│    ┌────────────────────────────────────────────────────────────────┐   │
│    │                    EXTERNAL SERVICES                           │   │
│    │                                                                │   │
│    │  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐  │   │
│    │  │ Emergency │  │    SMS    │  │  Location │  │  Analytics│  │   │
│    │  │  Services │  │  Gateway  │  │  Services │  │  Platform │  │   │
│    │  └───────────┘  └───────────┘  └───────────┘  └───────────┘  │   │
│    │                                                                │   │
│    └────────────────────────────────────────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Architecture Principles

| Principle | Description |
|-----------|-------------|
| **Edge-First** | Critical threat detection works entirely on-device without internet |
| **Privacy-First** | Audio never leaves device unless explicitly needed for evidence |
| **Fail-Safe** | System defaults to protective behavior on any failure |
| **Low-Latency** | Sub-2-second end-to-end threat detection |
| **Scalable** | Horizontal scaling for server components |
| **Resilient** | Graceful degradation when services unavailable |

### 3.3 Communication Patterns

| Pattern | Use Case | Protocol |
|---------|----------|----------|
| **WebSocket** | Real-time audio streaming | WSS |
| **REST** | Ride management, user settings | HTTPS |
| **Push Notifications** | Alert delivery | FCM/APNS |
| **Event-Driven** | Internal pipeline communication | Async Queues |

---

## 4. Technology Stack

### 4.1 Backend Stack

| Component | Technology | Version | Justification |
|-----------|------------|---------|---------------|
| **Language** | Python | 3.11+ | ML ecosystem, async support |
| **Framework** | FastAPI | 0.100+ | Async, WebSocket, auto-docs |
| **ML Runtime** | PyTorch | 2.0+ | Model compatibility |
| **Inference** | ONNX Runtime | 1.16+ | Optimized inference |
| **Task Queue** | asyncio | Built-in | Native async |
| **Cache** | Redis | 7.0+ | Real-time state |
| **Database** | PostgreSQL | 15+ | Relational data |
| **Object Storage** | S3/MinIO | - | Evidence storage |

### 4.2 Mobile Stack

| Component | Technology | Version | Justification |
|-----------|------------|---------|---------------|
| **Framework** | Flutter | 3.16+ | Cross-platform, performance |
| **Language** | Dart | 3.2+ | Flutter native |
| **ML Runtime** | ONNX Runtime Mobile | 1.16+ | On-device inference |
| **Audio** | flutter_sound | 9.0+ | Audio capture |
| **State** | Riverpod | 2.0+ | State management |
| **Network** | dio + web_socket | - | HTTP + WebSocket |

### 4.3 ML Models Stack

| Component | Model | Parameters | Latency | Purpose |
|-----------|-------|------------|---------|---------|
| **VAD** | TEN VAD | ~500KB | 10-16ms | Voice activity detection |
| **Noise Reduction** | RNNoise | 60KB | 10-20ms | Audio enhancement |
| **Speaker ID** | ECAPA-TDNN | ~7MB | 30-50ms | RVFM speaker identification |
| **ASR (Server)** | Whisper Small | 244MB | 500-1000ms | Full transcription |
| **ASR (Mobile)** | Whisper Tiny / Vosk | 39-50MB | 500-1500ms | Offline transcription |
| **Classification** | HingRoBERTa | 125MB (ONNX) | 50-100ms | Threat detection |
| **Keyword Spotting** | Custom CNN | ~2MB | <50ms | Emergency phrases |

### 4.4 Infrastructure Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Containerization** | Docker | Deployment consistency |
| **Orchestration** | Kubernetes | Production scaling |
| **CI/CD** | GitHub Actions | Automated pipelines |
| **Monitoring** | Prometheus + Grafana | Metrics and alerting |
| **Logging** | ELK Stack | Centralized logging |
| **CDN** | CloudFlare | Model weight distribution |

---

## 5. Component Deep Dive

### 5.1 Voice Activity Detection (VAD)

#### Selected: TEN VAD

**Why TEN VAD over alternatives:**

| Model | Latency | Accuracy | Size | Decision |
|-------|---------|----------|------|----------|
| **TEN VAD** | 10-16ms | Higher precision | ~500KB | ✅ Selected |
| Silero VAD | 15-30ms | 87.7% TPR | ~2MB | Backup option |
| WebRTC VAD | <1ms | 50% TPR | Tiny | ❌ Too inaccurate |

**Configuration:**
```python
TEN_VAD_CONFIG = {
    "sample_rate": 16000,
    "frame_size_ms": 16,        # 16ms frames
    "speech_threshold": 0.5,
    "silence_duration_ms": 300,  # End of speech after 300ms silence
}
```

**Integration Point:**
- Runs on-device (mobile) for offline capability
- First stage in processing pipeline
- Triggers subsequent processing only when speech detected

### 5.2 Noise Reduction

#### Selected: RNNoise

**Why RNNoise:**

| Model | Quality (PESQ) | Latency | Size | Platform |
|-------|----------------|---------|------|----------|
| DeepFilterNet3 | 3.5-4.0 | 10-20ms | ~2MB | ❌ Windows build issues |
| **RNNoise** | 3.88 | 10-20ms | 60KB | ✅ Cross-platform |
| GT-CRN | Good | Real-time | 48KB | ⚠️ Newer, less tested |

**Configuration:**
```python
RNNOISE_CONFIG = {
    "sample_rate": 48000,  # Native rate, resampled internally
    "frame_size": 480,     # 10ms at 48kHz
}
```

**Usage Context:**
- Essential for in-vehicle environments (road noise, engine, wind)
- Improves VAD accuracy by 15-20%
- Improves ASR accuracy by 10-15%

### 5.3 Automatic Speech Recognition (ASR)

#### Server-Side: Whisper Small

**Why Whisper Small:**

| Model | WER | RTFx | Hindi Support | Size |
|-------|-----|------|---------------|------|
| Whisper Large-v3 | 7.4% | 0.3-1.0x | ✅ Excellent | 1.5GB |
| **Whisper Small** | ~12% | ~50x | ✅ Good | 244MB |
| Whisper Base | ~15% | ~100x | ✅ Moderate | 74MB |
| Nemotron Streaming | 6% | Real-time | ❌ English only | 600MB |

**Whisper Small selected because:**
- Best balance of speed and Hindi accuracy
- 50x real-time processing
- Supports Hindi-English code-mixing
- Nemotron rejected due to English-only limitation

**Configuration:**
```python
WHISPER_CONFIG = {
    "model_size": "small",
    "device": "cuda",
    "compute_type": "float16",
    "language": "hi",           # Primary: Hindi
    "task": "transcribe",
    "beam_size": 1,             # Speed optimization
    "best_of": 1,               # Speed optimization
    "vad_filter": True,         # Skip silence
    "word_timestamps": False,   # Speed optimization
}
```

#### Mobile-Side: Whisper Tiny or Vosk

For offline capability:

| Model | Size | Latency | Hindi | Use Case |
|-------|------|---------|-------|----------|
| Whisper Tiny | 39MB | 500-1500ms | Moderate | Better accuracy |
| Vosk Small Hindi | 50MB | 300-800ms | Good | Lower latency |

### 5.4 Threat Classification

#### Selected: HingRoBERTa (ONNX Optimized)

**Why HingRoBERTa:**

| Model | Hindi-English | Speed | Accuracy |
|-------|---------------|-------|----------|
| MuRIL | ✅ Good | Slow | High |
| **HingRoBERTa** | ✅ Excellent | Fast | High |
| DistilBERT | ❌ English | Very Fast | Moderate |
| TinyBERT | ❌ English | Fastest | Lower |

**HingRoBERTa selected because:**
- Specifically trained on Hindi-English code-mixed data
- L3Cube models are state-of-the-art for Hinglish
- ONNX conversion provides 3-5x speedup

**Classification Labels:**

| Level | Label | Description | Action |
|-------|-------|-------------|--------|
| 0 | `green` | Normal conversation | Continue monitoring |
| 1 | `yellow` | Uncomfortable/tense | Heighten monitoring |
| 2 | `orange` | Concerning language | Prepare alert |
| 3 | `red` | Threatening/dangerous | Trigger alert |

**Example Classifications:**

| Text | Label | Confidence |
|------|-------|------------|
| "कितना समय लगेगा?" (How long will it take?) | green | 0.95 |
| "रास्ता बदल रहे हो क्या?" (Are you changing route?) | yellow | 0.78 |
| "चुप रहो वरना..." (Stay quiet or else...) | red | 0.92 |

---

## 6. Real-Time Voice Fingerprint Matching (RVFM)

### 6.1 The Problem with Traditional Diarization

Traditional speaker diarization (e.g., PyAnnote) requires:
- Full audio context (offline processing)
- Complex clustering algorithms (O(n²) complexity)
- 3-5 seconds processing time for 5 seconds of audio

**This is unacceptable for real-time threat detection.**

### 6.2 Our Innovation: RVFM

RVFM is a **novel approach** that transforms diarization from an unsupervised clustering problem into a supervised matching problem.

**Key Insight:** In ride-sharing, we have a **constrained scenario**:
- Known number of speakers (typically 2: driver + passenger)
- Ability to enroll speakers at ride start
- No need for clustering - just matching

### 6.3 RVFM Algorithm

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    RVFM: REAL-TIME VOICE FINGERPRINT MATCHING               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  PHASE 1: ENROLLMENT (First 10 seconds of ride)                            │
│  ════════════════════════════════════════════════                          │
│                                                                             │
│    ┌─────────────────────┐        ┌─────────────────────┐                  │
│    │   Driver speaks     │        │   Passenger speaks  │                  │
│    │   "Hello, welcome"  │        │   "Hi, going to..."│                  │
│    │   (3-5 seconds)     │        │   (3-5 seconds)     │                  │
│    └──────────┬──────────┘        └──────────┬──────────┘                  │
│               │                              │                              │
│               ▼                              ▼                              │
│    ┌─────────────────────┐        ┌─────────────────────┐                  │
│    │   ECAPA-TDNN        │        │   ECAPA-TDNN        │                  │
│    │   Encoder           │        │   Encoder           │                  │
│    │   (30ms inference)  │        │   (30ms inference)  │                  │
│    └──────────┬──────────┘        └──────────┬──────────┘                  │
│               │                              │                              │
│               ▼                              ▼                              │
│    ┌─────────────────────┐        ┌─────────────────────┐                  │
│    │   Driver            │        │   Passenger         │                  │
│    │   Fingerprint       │        │   Fingerprint       │                  │
│    │   (192-dim vector)  │        │   (192-dim vector)  │                  │
│    └─────────────────────┘        └─────────────────────┘                  │
│               │                              │                              │
│               └──────────────┬───────────────┘                              │
│                              ▼                                              │
│                   ┌─────────────────────┐                                  │
│                   │   Fingerprint Store │                                  │
│                   │   (In-memory)       │                                  │
│                   └─────────────────────┘                                  │
│                                                                             │
│  PHASE 2: REAL-TIME MATCHING (Rest of ride)                                │
│  ════════════════════════════════════════════                              │
│                                                                             │
│    ┌─────────────────────┐                                                 │
│    │   New Speech        │                                                 │
│    │   Segment           │                                                 │
│    │   (from VAD)        │                                                 │
│    └──────────┬──────────┘                                                 │
│               │                                                             │
│               ▼                                                             │
│    ┌─────────────────────┐                                                 │
│    │   ECAPA-TDNN        │                                                 │
│    │   Encoder           │         Time: ~30ms                             │
│    │                     │                                                 │
│    └──────────┬──────────┘                                                 │
│               │                                                             │
│               ▼                                                             │
│    ┌─────────────────────┐                                                 │
│    │   Current           │                                                 │
│    │   Embedding         │                                                 │
│    │   (192-dim vector)  │                                                 │
│    └──────────┬──────────┘                                                 │
│               │                                                             │
│               ▼                                                             │
│    ┌─────────────────────────────────────────────────────────────┐        │
│    │                  COSINE SIMILARITY COMPARISON               │        │
│    │                                                             │        │
│    │   sim_driver = cosine(embedding, driver_fingerprint)       │        │
│    │   sim_passenger = cosine(embedding, passenger_fingerprint) │        │
│    │                                                             │        │
│    │   speaker = argmax(sim_driver, sim_passenger)              │        │
│    │                                                             │        │
│    │   Time: <1ms                                                │        │
│    └─────────────────────────────────────────────────────────────┘        │
│               │                                                             │
│               ▼                                                             │
│    ┌─────────────────────┐                                                 │
│    │   Output:           │                                                 │
│    │   "DRIVER" or       │                                                 │
│    │   "PASSENGER" or    │                                                 │
│    │   "UNKNOWN"         │                                                 │
│    └─────────────────────┘                                                 │
│                                                                             │
│  TOTAL LATENCY: 30-50ms (vs 3-5 seconds for traditional diarization)      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 6.4 RVFM Technical Specifications

**Speaker Encoder Model:**

| Attribute | Value |
|-----------|-------|
| Model | ECAPA-TDNN |
| Source | SpeechBrain (speechbrain/spkrec-ecapa-voxceleb) |
| Embedding Dimension | 192 |
| Input | Variable length audio (min 0.5s) |
| Inference Time | ~30ms (GPU), ~100ms (CPU) |
| Accuracy (EER) | 0.80% on VoxCeleb |

**Matching Parameters:**

```python
RVFM_CONFIG = {
    "embedding_dim": 192,
    "similarity_threshold": 0.60,    # Minimum similarity for match
    "unknown_threshold": 0.40,       # Below this = unknown speaker
    "enrollment_duration_sec": 3.0,  # Minimum audio for enrollment
    "min_segment_duration_sec": 0.5, # Minimum segment for matching
}
```

### 6.5 RVFM Edge Cases

| Scenario | Detection | Action |
|----------|-----------|--------|
| Third person enters vehicle | Embedding distance > threshold from all enrolled | Label as "UNKNOWN", alert user |
| Speaker overlap | Both similarities high | Flag segment, use previous speaker |
| Phone call audio | Different acoustic signature | Detect via audio characteristics |
| Enrollment failure | No clear speech in enrollment | Retry enrollment, fall back to "Speaker 1/2" |
| Background TV/Radio | Different from enrolled voices | Ignore (low similarity) |

---

## 7. Data Flow & Pipeline Architecture

### 7.1 Async Event-Driven Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ASYNC EVENT-DRIVEN PIPELINE                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                         ┌─────────────────────────┐                        │
│                         │      Event Bus          │                        │
│                         │   (asyncio.Queue)       │                        │
│                         └───────────┬─────────────┘                        │
│                                     │                                       │
│      ┌──────────────────────────────┼──────────────────────────────┐       │
│      │                              │                              │       │
│      ▼                              ▼                              ▼       │
│  ┌─────────┐                  ┌───────────┐                  ┌─────────┐  │
│  │  Audio  │                  │Processing │                  │  Alert  │  │
│  │ Thread  │                  │  Workers  │                  │ Handler │  │
│  │         │                  │  (Pool)   │                  │         │  │
│  └────┬────┘                  └─────┬─────┘                  └────┬────┘  │
│       │                             │                             │       │
│       │                             │                             │       │
│       ▼                             ▼                             ▼       │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                                                                     │  │
│  │  STAGE 1      STAGE 2      STAGE 3      STAGE 4      STAGE 5       │  │
│  │  ─────────    ─────────    ─────────    ─────────    ─────────     │  │
│  │                                                                     │  │
│  │  ┌───────┐    ┌───────┐    ┌───────┐    ┌───────┐    ┌───────┐    │  │
│  │  │RNNoise│───►│TEN VAD│───►│ RVFM  │───►│Whisper│───►│HingBRT│    │  │
│  │  │       │    │       │    │       │    │       │    │       │    │  │
│  │  │ 15ms  │    │ 13ms  │    │ 40ms  │    │ 800ms │    │ 75ms  │    │  │
│  │  └───────┘    └───────┘    └───┬───┘    └───┬───┘    └───────┘    │  │
│  │                               │            │                       │  │
│  │                               └─────┬──────┘                       │  │
│  │                                     │                              │  │
│  │                              (PARALLEL EXECUTION)                  │  │
│  │                                                                     │  │
│  │  Queue 1      Queue 2      Queue 3      Queue 4      Queue 5       │  │
│  │  [Audio]─────►[Clean]─────►[Speech]────►[Trans]─────►[Threat]     │  │
│  │                                                                     │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  PIPELINE PARALLELISM:                                                     │
│  ─────────────────────                                                     │
│  While Chunk N is in Whisper, Chunk N+1 is in RVFM, Chunk N+2 is in VAD   │
│                                                                             │
│  Time ──────────────────────────────────────────────────────────────────►  │
│                                                                             │
│  Chunk 1: [Noise][VAD][RVFM]──────────[Whisper]──────────[HingBERT]       │
│  Chunk 2:       [Noise][VAD][RVFM]──────────[Whisper]──────────[HingBERT] │
│  Chunk 3:             [Noise][VAD][RVFM]──────────[Whisper]────────────── │
│  Chunk 4:                   [Noise][VAD][RVFM]──────────[Whisper]──────── │
│                                                                             │
│  Result: New output every ~200ms after initial ~950ms warmup               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 7.2 Data Structures

```python
@dataclass
class AudioChunk:
    """Raw audio chunk from capture."""
    data: np.ndarray          # float32, mono, 16kHz
    timestamp: float          # Unix timestamp
    duration_ms: float        # Chunk duration
    sample_rate: int = 16000

@dataclass
class SpeechSegment:
    """Detected speech segment after VAD."""
    audio: np.ndarray
    start_time: float
    end_time: float
    confidence: float         # VAD confidence

@dataclass
class IdentifiedSegment:
    """Speech segment with speaker identification."""
    audio: np.ndarray
    speaker: str              # "DRIVER", "PASSENGER", "UNKNOWN"
    speaker_confidence: float
    start_time: float
    end_time: float

@dataclass
class TranscriptionResult:
    """ASR output."""
    text: str
    language: str             # "hi", "en", "hi-en"
    confidence: float
    words: List[WordTiming]   # Optional word-level timestamps

@dataclass
class ThreatAssessment:
    """Final threat classification."""
    text: str
    speaker: str
    threat_level: str         # "green", "yellow", "orange", "red"
    confidence: float
    timestamp: float
    trigger_phrases: List[str]  # Detected threat phrases
```

### 7.3 Latency Budget

| Stage | Target | Maximum | Notes |
|-------|--------|---------|-------|
| Audio Capture | 30ms | 50ms | Chunk size |
| Noise Reduction | 15ms | 25ms | RNNoise |
| VAD | 13ms | 20ms | TEN VAD |
| Speaker ID | 40ms | 60ms | RVFM |
| ASR | 800ms | 1200ms | Whisper Small |
| Classification | 75ms | 100ms | HingBERT ONNX |
| **Total** | **~950ms** | **~1450ms** | End-to-end |

### 7.4 Database Schema

The database stores all persistent data including users, rides, voice profiles, and threat logs.

#### Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           DATABASE SCHEMA                                        │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│    ┌──────────┐         ┌──────────┐         ┌──────────────┐                   │
│    │  USERS   │────────<│  RIDES   │>────────│   ALERTS     │                   │
│    └──────────┘   1:N   └──────────┘   1:N   └──────────────┘                   │
│         │                    │                                                   │
│         │ 1:N                │ 1:N                                               │
│         ▼                    ├──────────────────┐                                │
│    ┌──────────┐              │                  │                                │
│    │ SPEAKERS │<─────────────┤                  │                                │
│    └──────────┘              │                  │                                │
│         ▲                    ▼                  ▼                                │
│         │           ┌───────────────┐  ┌──────────────┐                         │
│         └───────────│TRANSCRIPT_LOGS│  │ THREAT_LOGS  │                         │
│                     └───────────────┘  └──────────────┘                         │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

#### Table Descriptions

| Table | Purpose | Key Fields |
|-------|---------|------------|
| **users** | User accounts & emergency contacts | email, phone, emergency_contacts (JSON) |
| **speakers** | Voice fingerprints for RVFM | embedding (BLOB), role, is_enrolled |
| **rides** | Ride sessions | status, locations (JSON), threat tracking |
| **alerts** | Alert records with countdown | threat_level, countdown_seconds, escalation flags |
| **transcript_logs** | Speech-to-text history | text, speaker_id, timestamps |
| **threat_logs** | Threat assessments | level, score, categories, keywords |

#### Table: users

Stores registered user accounts.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Unique user identifier |
| email | VARCHAR(255) | Login email (unique, indexed) |
| phone | VARCHAR(20) | Phone for SMS alerts |
| name | VARCHAR(255) | Display name |
| password_hash | VARCHAR(255) | Encrypted password |
| emergency_contacts | JSON | List of {name, phone} contacts |
| notification_preferences | JSON | User settings |
| is_active | BOOLEAN | Account status |
| is_verified | BOOLEAN | Email/phone verified |
| created_at | DATETIME | Registration timestamp |

#### Table: speakers

Stores voice fingerprints for Real-time Voice Fingerprint Matching (RVFM).

| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Unique speaker identifier |
| user_id | UUID (FK) | Owner of this profile |
| role | ENUM | passenger / driver / unknown |
| name | VARCHAR(255) | Speaker name |
| embedding | BLOB | 192-dim ECAPA-TDNN vector (768 bytes) |
| embedding_version | VARCHAR(50) | Model version (e.g., "ecapa_tdnn_v1") |
| enrollment_audio_duration | FLOAT | Total enrolled audio (seconds) |
| enrollment_samples_count | INT | Number of voice samples |
| is_enrolled | BOOLEAN | Has valid voice profile |

**Usage:**
- At ride start, passenger enrolls voice (3-5 seconds of speech)
- During ride, incoming audio is compared against stored embeddings
- Cosine similarity determines speaker identity

#### Table: rides

Core table tracking each ride from start to finish.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Unique ride identifier |
| user_id | UUID (FK) | Passenger who booked |
| status | ENUM | pending/active/alert/emergency/completed/cancelled |
| passenger_speaker_id | UUID (FK) | Passenger's voice profile |
| driver_speaker_id | UUID (FK) | Driver's voice profile |
| start_location | JSON | {latitude, longitude, address} |
| end_location | JSON | Destination |
| current_location | JSON | Real-time GPS |
| scheduled_start | DATETIME | Planned pickup time |
| actual_start | DATETIME | When monitoring began |
| actual_end | DATETIME | When ride ended |
| max_threat_level | ENUM | Highest threat detected |
| threat_count | INT | Total threats in ride |
| alert_triggered | BOOLEAN | Was alert ever triggered |
| vehicle_info | JSON | {license_plate, make, model, color} |

**Status Flow:**
```
pending → active → completed
   ↓        ↓
cancelled  alert → emergency
              ↓
           (user cancels)
```

#### Table: alerts

Records every alert triggered during rides.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Unique alert identifier |
| ride_id | UUID (FK) | Associated ride |
| threat_level | ENUM | safe/low/medium/high/critical |
| threat_score | FLOAT | 0.0 to 1.0 |
| trigger_reason | TEXT | Why alert triggered |
| categories | JSON | ["verbal_abuse", "threat"] |
| keywords_detected | JSON | Dangerous words found |
| is_active | BOOLEAN | Currently active |
| is_cancelled | BOOLEAN | User cancelled |
| cancelled_by_user | BOOLEAN | User pressed "I'm safe" |
| escalated_to_emergency | BOOLEAN | Called emergency services |
| countdown_started_at | DATETIME | When countdown began |
| countdown_seconds | INT | Seconds before auto-escalation (default: 30) |
| location | JSON | GPS at alert time |
| emergency_contacts_notified | BOOLEAN | Were contacts notified |
| triggered_at | DATETIME | When alert fired |
| resolved_at | DATETIME | When alert ended |

#### Table: transcript_logs

Stores every transcribed speech segment.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Unique transcript identifier |
| ride_id | UUID (FK) | Associated ride |
| text | TEXT | The transcribed speech |
| speaker_id | UUID (FK) | Who said it (from RVFM) |
| speaker_role | ENUM | passenger/driver/unknown |
| language | VARCHAR(10) | Detected language (hi/en) |
| confidence | FLOAT | ASR confidence score |
| start_time | FLOAT | Seconds from ride start |
| end_time | FLOAT | Seconds from ride start |
| created_at | DATETIME | When transcribed |

#### Table: threat_logs

Records every threat analysis result.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID (PK) | Unique threat log identifier |
| ride_id | UUID (FK) | Associated ride |
| level | ENUM | safe/low/medium/high/critical |
| score | FLOAT | 0.0 to 1.0 threat score |
| confidence | FLOAT | Model confidence |
| categories | JSON | Threat categories detected |
| keywords_detected | JSON | Dangerous keywords found |
| transcript_id | UUID (FK) | Related transcript |
| transcript_text | TEXT | The analyzed text |
| speaker_id | UUID (FK) | Who said it |
| speaker_role | ENUM | passenger/driver/unknown |
| model_version | VARCHAR(50) | ML model version |
| assessed_at | DATETIME | When analyzed |

#### Database Indexes

| Table | Index | Purpose |
|-------|-------|---------|
| users | ix_users_email | Fast login lookup |
| speakers | ix_speakers_user_role | Find user's speakers by role |
| rides | ix_rides_user_status | Find user's active rides |
| rides | ix_rides_user_created | Ride history queries |
| transcript_logs | ix_transcripts_ride_time | Chronological transcript retrieval |
| threat_logs | ix_threats_ride_level | Find threats by severity |

#### Data Flow During a Ride

```
1. RIDE CREATED
   └─→ INSERT rides (status: pending)

2. VOICE ENROLLED
   └─→ UPDATE speakers (embedding, is_enrolled: true)

3. RIDE STARTED
   └─→ UPDATE rides (status: active, actual_start)

4. AUDIO PROCESSED (every ~1 second)
   ├─→ INSERT transcript_logs (text, speaker_id)
   └─→ INSERT threat_logs (level, score, categories)

5. THREAT DETECTED (score > 0.8)
   ├─→ INSERT alerts (is_active: true, countdown: 30)
   └─→ UPDATE rides (status: alert)

6. USER CANCELS ALERT
   ├─→ UPDATE alerts (is_cancelled: true)
   └─→ UPDATE rides (status: active)

7. COUNTDOWN EXPIRES (no cancellation)
   ├─→ UPDATE alerts (escalated_to_emergency: true)
   ├─→ UPDATE rides (status: emergency)
   └─→ NOTIFY emergency contacts

8. RIDE ENDS
   └─→ UPDATE rides (status: completed, actual_end)
```

#### Development vs Production

| Environment | Database | Notes |
|-------------|----------|-------|
| Development | SQLite | File: `backend/saferide.db` |
| Production | PostgreSQL | Connection pooling, replication |

---

## 8. API Specification

### 8.1 WebSocket API

#### Connection: `/ws/audio/{ride_id}`

**Purpose:** Real-time bidirectional audio streaming

**Client → Server (Binary):**
```
Audio frames: 16-bit PCM, 16kHz, mono
Frame size: 480 samples (30ms)
```

**Server → Client (JSON):**

```json
// Transcript event
{
    "type": "transcript",
    "timestamp": 1706745600.123,
    "speaker": "DRIVER",
    "text": "कहाँ जाना है?",
    "threat_level": "green",
    "confidence": 0.92
}

// Threat alert event
{
    "type": "threat",
    "timestamp": 1706745612.456,
    "level": "red",
    "speaker": "DRIVER",
    "text": "चुप रहो वरना...",
    "reason": "Threatening language detected",
    "auto_alert_in_seconds": 10
}

// Status event
{
    "type": "status",
    "message": "Connected",
    "ride_id": "abc123"
}
```

### 8.2 REST API

#### Rides

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/rides` | Create new ride session |
| GET | `/api/rides/{ride_id}` | Get ride status |
| PUT | `/api/rides/{ride_id}` | Update ride |
| DELETE | `/api/rides/{ride_id}` | End ride |

#### Speaker Enrollment

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/rides/{ride_id}/enroll` | Enroll speaker voice |
| GET | `/api/rides/{ride_id}/speakers` | Get enrolled speakers |

#### Alerts

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/rides/{ride_id}/alert` | Trigger manual alert |
| PUT | `/api/rides/{ride_id}/alert/cancel` | Cancel pending alert |
| GET | `/api/rides/{ride_id}/alerts` | Get alert history |

### 8.3 API Examples

**Create Ride:**
```bash
POST /api/rides
Content-Type: application/json

{
    "passenger_id": "user_123",
    "driver_name": "Rajesh Kumar",
    "vehicle_number": "DL1CAB1234",
    "destination": "Connaught Place, Delhi",
    "emergency_contacts": [
        {"name": "Mom", "phone": "+91-9876543210"}
    ]
}

Response:
{
    "ride_id": "ride_abc123",
    "websocket_url": "wss://api.saferide.app/ws/audio/ride_abc123",
    "status": "created",
    "created_at": "2026-02-01T10:30:00Z"
}
```

**Enroll Speaker:**
```bash
POST /api/rides/ride_abc123/enroll
Content-Type: application/json

{
    "speaker_type": "passenger",
    "audio_base64": "UklGRiQAAABXQVZFZm10IBAAAA..."  // 3-5 seconds of speech
}

Response:
{
    "status": "enrolled",
    "speaker_type": "passenger",
    "fingerprint_id": "fp_xyz789"
}
```

---

## 9. Mobile Architecture

### 9.1 Flutter App Structure

```
📁 mobile/
├── 📁 lib/
│   ├── 📁 core/
│   │   ├── 📁 config/           # App configuration
│   │   ├── 📁 di/               # Dependency injection
│   │   ├── 📁 routing/          # Navigation
│   │   └── 📁 theme/            # UI theming
│   │
│   ├── 📁 data/
│   │   ├── 📁 models/           # Data models
│   │   ├── 📁 repositories/     # Data repositories
│   │   └── 📁 sources/          # Remote/local data sources
│   │
│   ├── 📁 domain/
│   │   ├── 📁 entities/         # Business entities
│   │   ├── 📁 repositories/     # Repository interfaces
│   │   └── 📁 usecases/         # Business logic
│   │
│   ├── 📁 presentation/
│   │   ├── 📁 screens/
│   │   │   ├── 📁 home/
│   │   │   ├── 📁 ride/
│   │   │   ├── 📁 alert/
│   │   │   └── 📁 settings/
│   │   ├── 📁 widgets/          # Reusable widgets
│   │   └── 📁 providers/        # State providers
│   │
│   ├── 📁 services/
│   │   ├── audio_service.dart   # Audio capture
│   │   ├── ml_service.dart      # On-device ML
│   │   ├── api_service.dart     # Server communication
│   │   ├── location_service.dart
│   │   └── notification_service.dart
│   │
│   └── main.dart
│
├── 📁 assets/
│   ├── 📁 models/               # ML model files
│   │   ├── vad_ten.onnx
│   │   ├── rnnoise.onnx
│   │   ├── keyword_spotter.tflite
│   │   └── threat_classifier_lite.tflite
│   ├── 📁 images/
│   └── 📁 fonts/
│
├── 📁 android/
├── 📁 ios/
├── pubspec.yaml
└── README.md
```

### 9.2 Mobile Processing Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       MOBILE PROCESSING PIPELINE                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     ALWAYS ON-DEVICE                                │   │
│  │                                                                     │   │
│  │  ┌─────────┐    ┌─────────┐    ┌─────────────────┐                │   │
│  │  │  Mic    │───►│ RNNoise │───►│    TEN VAD      │                │   │
│  │  │ Capture │    │  (60KB) │    │    (~500KB)     │                │   │
│  │  └─────────┘    └─────────┘    └────────┬────────┘                │   │
│  │                                         │                          │   │
│  │                              ┌──────────┴──────────┐               │   │
│  │                              ▼                     ▼               │   │
│  │                    ┌──────────────────┐  ┌──────────────────┐     │   │
│  │                    │ Keyword Spotter  │  │ Audio Classifier │     │   │
│  │                    │ "बचाओ", "Help"   │  │  (Distress/Anger)│     │   │
│  │                    │     (~2MB)       │  │     (~5MB)       │     │   │
│  │                    └────────┬─────────┘  └────────┬─────────┘     │   │
│  │                             │                     │                │   │
│  │                             ▼                     ▼                │   │
│  │                    ┌─────────────────────────────────────┐        │   │
│  │                    │         LOCAL ALERT ENGINE          │        │   │
│  │                    │                                     │        │   │
│  │                    │  Keyword detected? → IMMEDIATE ALERT│        │   │
│  │                    │  Distress audio?   → YELLOW/ORANGE  │        │   │
│  │                    │                                     │        │   │
│  │                    └─────────────────────────────────────┘        │   │
│  │                                                                     │   │
│  │  WORKS COMPLETELY OFFLINE - NO INTERNET REQUIRED                   │   │
│  │                                                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                          │                                  │
│                                          │ If online                        │
│                                          ▼                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     ENHANCED (WITH SERVER)                          │   │
│  │                                                                     │   │
│  │  Audio Stream ──────────► WebSocket ──────────► Server Pipeline    │   │
│  │                                                                     │   │
│  │  Server provides:                                                   │   │
│  │  • Full transcription (Whisper Small)                              │   │
│  │  • Advanced threat analysis (HingBERT)                             │   │
│  │  • Speaker identification (RVFM)                                   │   │
│  │  • Evidence storage                                                 │   │
│  │                                                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 9.3 Key Mobile Considerations

| Aspect | Approach |
|--------|----------|
| **Battery** | Optimize VAD to minimize wake-ups; batch network calls |
| **Memory** | Load models lazily; unload when backgrounded |
| **Storage** | Cache models on first download; ~20MB total |
| **Background** | Use foreground service (Android) / background modes (iOS) |
| **Permissions** | Microphone (required), Location (optional), Notifications |

---

## 10. On-Device vs Server Processing

### 10.1 Processing Distribution

| Component | On-Device | Server | Rationale |
|-----------|-----------|--------|-----------|
| Audio Capture | ✅ | - | Must be local |
| Noise Reduction | ✅ | - | Low latency required |
| VAD | ✅ | - | Must work offline |
| Keyword Spotting | ✅ | - | Immediate alerts offline |
| Audio Classification | ✅ | - | Offline threat detection |
| Speaker ID (RVFM) | ⚠️ Optional | ✅ Full | Model size vs accuracy |
| ASR | ⚠️ Lite | ✅ Full | Hindi accuracy |
| Threat Classification | ⚠️ Lite | ✅ Full | Nuanced understanding |
| Evidence Storage | - | ✅ | Legal requirements |

### 10.2 Offline Capabilities

**Must work offline:**
- Basic threat keyword detection
- Distress/aggressive audio detection
- Emergency call trigger
- Local alert notification
- GPS location capture (for when online)

**Enhanced when online:**
- Full conversation transcription
- Nuanced threat analysis
- Speaker identification
- Real-time evidence streaming
- Emergency contact notification

---

## 11. Security & Privacy

### 11.1 Privacy Principles

| Principle | Implementation |
|-----------|----------------|
| **Data Minimization** | Process audio locally; only send when needed |
| **User Control** | User can delete all data; opt-out of cloud features |
| **Encryption** | E2E encryption for audio streams; TLS 1.3 minimum |
| **Anonymization** | No PII in analytics; fingerprints are not reversible |
| **Retention** | Evidence kept only as long as legally required |

### 11.2 Security Measures

| Threat | Mitigation |
|--------|------------|
| Eavesdropping | TLS 1.3, certificate pinning |
| Man-in-middle | Certificate transparency, HSTS |
| Device compromise | Local model encryption, secure enclave for keys |
| Server breach | Encrypted storage, minimal PII |
| Replay attacks | Timestamp validation, nonce tokens |

### 11.3 Data Flow Security

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         DATA SECURITY FLOW                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│   Mobile Device                                Server                   │
│   ─────────────                                ──────                   │
│                                                                         │
│   [Audio] ──► [On-device processing]                                   │
│                      │                                                  │
│                      │ (Audio never leaves device by default)          │
│                      │                                                  │
│                      ▼                                                  │
│   [Threat Detected] ──► User consents ──► [TLS 1.3 Encrypted]         │
│                                                    │                    │
│                                                    ▼                    │
│                                           [Server Processing]          │
│                                                    │                    │
│                                                    ▼                    │
│                                           [Encrypted Storage]          │
│                                           (AES-256)                    │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 12. Performance Targets

### 12.1 Latency Targets

| Metric | Target | Maximum | Current v1 |
|--------|--------|---------|------------|
| End-to-end threat detection | <2s | 3s | 10-22s |
| Keyword detection (offline) | <100ms | 200ms | N/A |
| Audio classification (offline) | <200ms | 300ms | N/A |
| Alert trigger to notification | <500ms | 1s | 3-5s |

### 12.2 Accuracy Targets

| Metric | Target | Notes |
|--------|--------|-------|
| VAD accuracy | >95% | Speech detection |
| ASR WER (Hindi) | <15% | Word error rate |
| Threat classification | >90% | Precision/Recall |
| Speaker identification | >95% | 2-speaker scenario |
| False positive rate | <5% | Critical for user trust |

### 12.3 Resource Targets

| Platform | CPU | Memory | Battery |
|----------|-----|--------|---------|
| Server | 4 cores | 8GB | N/A |
| Mobile (active) | 30% max | 200MB | 5%/hour |
| Mobile (background) | 5% max | 100MB | 1%/hour |

---

## 13. Project Structure

### 13.1 Monorepo Layout

```
📁 SafeRide-v2/
│
├── 📁 backend/                      # Python FastAPI Server
│   ├── 📁 src/
│   │   ├── 📁 api/
│   │   │   ├── __init__.py
│   │   │   ├── main.py              # FastAPI app
│   │   │   ├── routes/
│   │   │   │   ├── rides.py         # Ride management
│   │   │   │   ├── audio.py         # WebSocket handlers
│   │   │   │   └── alerts.py        # Alert endpoints
│   │   │   ├── middleware/
│   │   │   │   ├── auth.py
│   │   │   │   └── logging.py
│   │   │   └── schemas/
│   │   │       └── models.py        # Pydantic models
│   │   │
│   │   ├── 📁 pipeline/
│   │   │   ├── __init__.py
│   │   │   ├── orchestrator.py      # Async pipeline manager
│   │   │   ├── stages/
│   │   │   │   ├── noise.py         # RNNoise wrapper
│   │   │   │   ├── vad.py           # TEN VAD wrapper
│   │   │   │   ├── rvfm.py          # Speaker identification
│   │   │   │   ├── asr.py           # Whisper wrapper
│   │   │   │   └── classifier.py    # HingBERT wrapper
│   │   │   └── queues.py            # Async queue management
│   │   │
│   │   ├── 📁 models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py              # Base model interface
│   │   │   ├── vad_ten.py
│   │   │   ├── whisper_streaming.py
│   │   │   ├── ecapa_tdnn.py
│   │   │   └── hingbert.py
│   │   │
│   │   ├── 📁 core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py            # Configuration
│   │   │   ├── logging.py           # Structured logging
│   │   │   ├── types.py             # Type definitions
│   │   │   └── exceptions.py        # Custom exceptions
│   │   │
│   │   └── 📁 services/
│   │       ├── __init__.py
│   │       ├── alert_service.py     # Alert management
│   │       ├── storage_service.py   # Evidence storage
│   │       └── notification_service.py
│   │
│   ├── 📁 tests/
│   │   ├── 📁 unit/
│   │   ├── 📁 integration/
│   │   └── 📁 e2e/
│   │
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── Dockerfile
│   └── README.md
│
├── 📁 mobile/                       # Flutter Mobile App
│   ├── 📁 lib/
│   │   ├── 📁 core/
│   │   ├── 📁 data/
│   │   ├── 📁 domain/
│   │   ├── 📁 presentation/
│   │   ├── 📁 services/
│   │   └── main.dart
│   ├── 📁 assets/models/
│   ├── 📁 android/
│   ├── 📁 ios/
│   ├── pubspec.yaml
│   └── README.md
│
├── 📁 models/                       # Shared ML Models
│   ├── 📁 training/
│   │   ├── threat_classifier/
│   │   └── keyword_spotter/
│   ├── 📁 export/
│   │   ├── export_to_onnx.py
│   │   └── export_to_tflite.py
│   ├── 📁 weights/
│   │   ├── .gitkeep
│   │   └── README.md              # Download instructions
│   └── README.md
│
├── 📁 docs/
│   ├── architecture.md            # This document
│   ├── api-reference.md
│   ├── mobile-setup.md
│   ├── deployment.md
│   └── contributing.md
│
├── 📁 scripts/
│   ├── setup_dev.sh
│   ├── run_backend.sh
│   ├── run_tests.sh
│   └── build_mobile.sh
│
├── 📁 deployments/
│   ├── docker-compose.yml
│   ├── docker-compose.prod.yml
│   └── 📁 kubernetes/
│
├── .github/
│   └── workflows/
│       ├── backend-ci.yml
│       ├── mobile-ci.yml
│       └── release.yml
│
├── .gitignore
├── README.md
└── LICENSE
```

---

## 14. Development Phases

### Phase 1: Backend Foundation (Weeks 1-2)

**Goals:**
- [ ] Project setup with proper structure
- [ ] FastAPI server with WebSocket support
- [ ] Async pipeline skeleton
- [ ] Basic model integration (VAD, ASR)
- [ ] REST API for ride management
- [ ] Unit tests for core components

**Deliverables:**
- Working WebSocket audio streaming
- Basic threat detection (without RVFM)
- API documentation (Swagger)

### Phase 2: RVFM Implementation (Week 3)

**Goals:**
- [ ] ECAPA-TDNN integration
- [ ] Enrollment API
- [ ] Real-time speaker matching
- [ ] Fingerprint storage

**Deliverables:**
- Working speaker identification
- Enrollment flow tested
- Integration tests passing

### Phase 3: Mobile App Foundation (Weeks 4-5)

**Goals:**
- [ ] Flutter project setup
- [ ] Audio capture service
- [ ] WebSocket client
- [ ] Basic UI screens
- [ ] State management (Riverpod)

**Deliverables:**
- App connects to backend
- Audio streaming works
- Receives threat notifications

### Phase 4: On-Device ML (Weeks 6-7)

**Goals:**
- [ ] Model export to ONNX/TFLite
- [ ] On-device VAD (TEN VAD)
- [ ] On-device noise reduction (RNNoise)
- [ ] Keyword spotting model
- [ ] Offline alert capability

**Deliverables:**
- App works offline for basic threats
- Models load efficiently
- Battery optimized

### Phase 5: Integration & Polish (Weeks 8-9)

**Goals:**
- [ ] Online/offline sync logic
- [ ] Emergency services integration
- [ ] UI/UX polish
- [ ] Performance optimization
- [ ] Comprehensive testing

**Deliverables:**
- Beta-ready application
- Documentation complete
- CI/CD pipelines working

### Phase 6: Beta Testing (Weeks 10-12)

**Goals:**
- [ ] Limited user beta
- [ ] Feedback collection
- [ ] Bug fixes
- [ ] Performance tuning
- [ ] Security audit

**Deliverables:**
- Production-ready v2.0

---

## 15. References & Resources

### 15.1 ML Models

| Model | Source | License |
|-------|--------|---------|
| TEN VAD | [GitHub](https://github.com/TEN-framework/ten-vad) | MIT |
| RNNoise | [GitHub](https://github.com/xiph/rnnoise) | BSD-3 |
| ECAPA-TDNN | [SpeechBrain](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb) | Apache 2.0 |
| Whisper | [OpenAI](https://github.com/openai/whisper) | MIT |
| HingRoBERTa | [L3Cube](https://huggingface.co/l3cube-pune/hing-roberta) | MIT |

### 15.2 Research Papers

1. **ECAPA-TDNN:** Desplanques, B., et al. "ECAPA-TDNN: Emphasized Channel Attention, Propagation and Aggregation in TDNN Based Speaker Verification" (2020)

2. **Whisper:** Radford, A., et al. "Robust Speech Recognition via Large-Scale Weak Supervision" (2022)

3. **HingBERT:** Nayak, R., et al. "L3Cube-HingCorpus and HingBERT: A Code Mixed Hindi-English Dataset and BERT Language Models" (2022)

### 15.3 Technical Documentation

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Flutter Documentation](https://flutter.dev/docs)
- [ONNX Runtime](https://onnxruntime.ai/docs/)
- [SpeechBrain](https://speechbrain.github.io/)

### 15.4 Related Projects

- [Whisper Streaming](https://github.com/ufal/whisper_streaming)
- [Silero VAD](https://github.com/snakers4/silero-vad)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 2.1 | Feb 2, 2026 | SafeRide Team | Added comprehensive database schema section (7.4) |
| 2.0 | Feb 2026 | SafeRide Team | Complete architecture redesign |
| 1.0 | Jan 2026 | SafeRide Team | Initial prototype |

---

## Approval

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Technical Lead | | | |
| Project Manager | | | |
| Security Review | | | |

---

*This document is the authoritative technical specification for SafeRide v2. All implementation decisions should align with this architecture.*
