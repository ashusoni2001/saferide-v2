# SafeRide v2 - Technical Architecture Document

> **Version:** 2.8
> **Date:** February 24, 2026
> **Status:** Tier 4 Complete (Session 16). Notification system, auto-escalation, emergency contacts, 111 tests. ~82% MVP.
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
- **Sub-2-second latency** for threat detection *(ACHIEVED: ~950ms measured)*
- **Mobile-first** deployment (iOS & Android) *(Android working; iOS not built)*
- **Edge-first processing** (works offline) *(NOT YET: currently server-only, on-device ML is Phase 7)*
- **Real-time streaming** architecture *(ACHIEVED: WebSocket streaming proven on physical device)*
- **Parallel processing** pipeline *(ACHIEVED: ASR || RVFM parallel execution)*

### 1.3 Key Innovations

| Innovation | Description | Status |
|------------|-------------|--------|
| **RVFM** | Real-time Voice Fingerprint Matching - A novel approach to speaker diarization achieving 30-50ms latency vs 3-5 seconds for traditional methods | Model works, but no speakers enrolled yet. Matching always returns UNKNOWN until enrollment is wired to pipeline. |
| **Hybrid Edge-Cloud** | Critical processing on-device, enhanced analysis on server | **Server-only currently.** On-device ML (Phase 7) not started. |
| **Parallel Pipeline** | Async event-driven architecture with concurrent stage processing | **Working.** ASR and RVFM run in parallel. |
| **Multi-tier Threat Detection** | Keyword spotting → Fine-tuned transformer → Full NLP analysis | **Both tiers working.** Keyword Tier 1 (<1ms) + fine-tuned HingRoBERTa Tier 2 (~12ms, F1=0.932). Audio classification not implemented. |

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
│    │  │  [NR]─►[Silero VAD]─►[ASR ║ RVFM]─►[Aggregator]─►[Classifier]│  │
│    │  │                         │      │                │      │     │     │
│    │  │                         └──────┘                │      │     │     │
│    │  │                        (Parallel)               │      │     │     │
│    │  │  NOTE: Actually uses Silero VAD, not TEN VAD         │     │     │
│    │  │                                                     │     │     │
│    │  └─────────────────────────────────────────────────────┘     │     │
│    │                       │                                       │     │
│    │                       ▼                                       │     │
│    │  ┌─────────────────────────────────────────────────────┐     │     │
│    │  │              PERSISTENCE LAYER                      │     │     │
│    │  │                                                     │     │     │
│    │  │  ┌───────────┐  ┌───────────┐  ┌───────────┐       │     │     │
│    │  │  │   Redis   │  │  SQLite   │  │   S3/Blob │       │     │     │
│    │  │  │ NOT USED  │  │  (Dev DB) │  │ NOT IMPL  │       │     │     │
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
│    │  │ NOT IMPL  │  │ NOT IMPL  │  │ NOT IMPL  │  │ NOT IMPL  │  │   │
│    │  └───────────┘  └───────────┘  └───────────┘  └───────────┘  │   │
│    │                                                                │   │
│    └────────────────────────────────────────────────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Architecture Principles

| Principle | Description | Current Reality |
|-----------|-------------|-----------------|
| **Edge-First** | Critical threat detection works entirely on-device without internet | **NOT YET** — all processing is server-side. On-device ML is Phase 7. |
| **Privacy-First** | Audio never leaves device unless explicitly needed for evidence | **INVERTED** — all audio streams to server for processing. |
| **Fail-Safe** | System defaults to protective behavior on any failure | **Partial** — classifier defaults to SAFE on error, pipeline has graceful fallbacks. |
| **Low-Latency** | Sub-2-second end-to-end threat detection | **ACHIEVED** — ~950ms measured. |
| **Scalable** | Horizontal scaling for server components | **Not yet** — single instance, SQLite, no K8s. |
| **Resilient** | Graceful degradation when services unavailable | **Partial** — WebSocket reconnects, pipeline stages have error fallbacks. No offline mode. |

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
| **Cache** | Redis | 7.0+ | Real-time state — **CONFIGURED BUT NOT USED** |
| **Database** | PostgreSQL | 15+ | Relational data — **Using SQLite for dev** |
| **Object Storage** | S3/MinIO | - | Evidence storage — **NOT IMPLEMENTED** |

### 4.2 Mobile Stack

| Component | Technology | Version | Justification |
|-----------|------------|---------|---------------|
| **Framework** | Flutter | 3.38.9 | Cross-platform, performance |
| **Language** | Dart | 3.8.3 | Flutter native |
| **ML Runtime** | ONNX Runtime Mobile | 1.16+ | On-device inference — **NOT IMPLEMENTED** |
| **Audio** | record | ^6.0.0 | Audio capture (was flutter_sound, changed to record package) |
| **State** | Riverpod | ^2.6.1 | State management — **IMPLEMENTED (Session 14): 5 provider files, ConsumerStatefulWidgets** |
| **Network** | dio + web_socket_channel | - | HTTP + WebSocket |

### 4.3 ML Models Stack

| Component | Model | Parameters | Latency | Purpose |
|-----------|-------|------------|---------|---------|
| **VAD** | **Silero VAD** | ~2MB | ~13ms | Voice activity detection — **Working. Silence hangover 1.8s for longer segments. Known issue: triggers on background music.** |
| **Noise Reduction** | DeepFilterNet3 / Spectral | ~50MB | ~15ms | Audio enhancement — **DeepFilterNet3 available but DISABLED (resampling artifacts degrade Hindi). Pipeline runs without NR.** |
| **Speaker ID** | ECAPA-TDNN | ~7MB | ~40ms | RVFM speaker identification — **Model works, no speakers enrolled** |
| **ASR (Server)** | **Whisper large-v3-turbo** | ~2.5GB | ~500-800ms | Full transcription — **Working on physical phone. Forced Hindi language. 8/12 Hinglish transcriptions excellent (Session 15).** |
| **ASR (Mobile)** | Whisper Tiny / Vosk | 39-50MB | 500-1500ms | Offline transcription — **NOT IMPLEMENTED** |
| **Classification** | **HingRoBERTa-Mixed** | ~1.1GB | ~12ms | Threat detection — **FINE-TUNED (Session 12): F1-macro=0.932, 6 categories, multi-label with ASL. FP rate 28% on safe text.** |
| **Keyword Spotting** | Custom CNN | ~2MB | <50ms | Emergency phrases — **NOT IMPLEMENTED (on-device)** |

### 4.4 Infrastructure Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Containerization** | Docker | Deployment consistency |
| **Orchestration** | Kubernetes | Production scaling — **NOT DEPLOYED** |
| **CI/CD** | GitHub Actions | Automated pipelines — **Workflow files exist** |
| **Monitoring** | Prometheus + Grafana | Metrics and alerting — **NOT SET UP** |
| **Logging** | Loguru | Structured logging — **Working (not ELK)** |
| **CDN** | CloudFlare | Model weight distribution — **NOT SET UP** |

---

## 5. Component Deep Dive

### 5.1 Voice Activity Detection (VAD)

#### ~~Selected: TEN VAD~~ → Actually Using: Silero VAD

> **REALITY CHECK (Feb 6, 2026):** TEN VAD was the original plan but **Silero VAD** was implemented instead. TEN VAD remains a future option.

**What's actually implemented:**

| Model | Latency | Accuracy | Size | Decision |
|-------|---------|----------|------|----------|
| TEN VAD | 10-16ms | Higher precision | ~500KB | Originally planned, not implemented |
| **Silero VAD** | ~13ms | Good | ~2MB | **✅ Actually used** |
| WebRTC VAD | <1ms | 50% TPR | Tiny | ❌ Too inaccurate |

**Actual Configuration (in pipeline):**
```python
# Silero VAD loaded via torch.hub
# 512-sample chunks at 16kHz
# Silence hangover: 7 chunks (~560ms) before speech-end
# Duration: calculated from sample count (len(audio)/sample_rate)
# NOT from wall-clock timestamps (Whisper blocks event loop)
```

**Integration Point:**
- Runs on **server** (not on-device — on-device ML is Phase 7, not implemented)
- Second stage in processing pipeline (after NoiseReduction)
- Triggers subsequent processing only when speech detected
- State machine buffers audio during speech, emits SPEECH_END with full audio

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

#### Mobile-Side: Whisper Tiny or Vosk — NOT IMPLEMENTED

> **REALITY CHECK:** On-device ASR is Phase 7 and has not been started. The mobile app currently streams all audio to the server for processing. There is no offline transcription capability.

For offline capability (future):

| Model | Size | Latency | Hindi | Use Case |
|-------|------|---------|-------|----------|
| Whisper Tiny | 39MB | 500-1500ms | Moderate | Better accuracy |
| Vosk Small Hindi | 50MB | 300-800ms | Good | Lower latency |

### 5.4 Threat Classification

#### Selected: HingRoBERTa-Mixed (l3cube-pune/hing-roberta-mixed) — FINE-TUNED

> **UPDATE (Feb 23, 2026 — Session 12):** The classifier has been **fine-tuned** on 19,735 Hindi/Hinglish samples with Asymmetric Loss. Both keyword (Tier 1) and transformer (Tier 2) tiers are fully functional. F1-macro=0.932 on combined test set.

**Two-Tier Classification System:**

| Tier | Status | How it works | Latency |
|------|--------|-------------|---------|
| **Tier 1: Keyword Matching** | **Working** | Scans for Hindi/English threat keywords, returns immediately with 0.95 confidence | <1ms |
| **Tier 2: Fine-tuned Transformer** | **Working** | HingRoBERTa-Mixed with 6-class multi-label sigmoid head, per-category optimized thresholds | ~12ms |

**Why HingRoBERTa-Mixed:**

5 models were evaluated via 5-fold cross-validation:

| Model | HuggingFace ID | CV F1-macro | Status |
|-------|----------------|-------------|--------|
| MuRIL | `google/muril-base-cased` | — | Failed (torch CVE) |
| **HingRoBERTa-Mixed** | `l3cube-pune/hing-roberta-mixed` | **0.916 ± 0.002** | **Winner** |
| XLM-RoBERTa | `FacebookAI/xlm-roberta-base` | — | Partial (serialization error) |
| mDeBERTa v3 | `microsoft/mdeberta-v3-base` | — | Failed (torch CVE) |
| IndicBERT v2 | `ai4bharat/IndicBERTv2-MLM-Sam-TLM` | — | Failed (torch CVE) |

**HingRoBERTa-Mixed selected because:**
- XLM-RoBERTa further pre-trained on 52.93M Hinglish tweets (1.04B tokens)
- Handles both Devanagari and Roman script (matching Whisper ASR output)
- Most stable CV performance (std=0.002)
- SOTA on GLUECoS Hinglish benchmarks

**Training Details:**
- **Data:** 15,735 real samples (HASOC, TRAC-1, L3Cube Hindi Abusive, Jigsaw, HateXplain) + 4,000 synthetic (ride-specific scenarios)
- **Loss:** Weighted Asymmetric Loss (γ+=0, γ-=4, clip=0.05, ENS class weights)
- **Regularization:** Weight decay 0.01, head dropout 0.3, label smoothing 0.05, early stopping (patience=3)
- **Hardware:** RTX 4070 Laptop GPU, fp16 mixed precision, ~35 min final training

**Classification Categories (6-class multi-label):**

| Category | Threshold | Description | Action |
|----------|-----------|-------------|--------|
| `safe` | 0.50 | Normal conversation | Continue monitoring |
| `verbal_abuse` | 0.40 | Insults, profanity, derogatory language | Heighten monitoring |
| `threat` | 0.55 | Direct threats of harm | Prepare alert |
| `sexual_harassment` | 0.40 | Unwanted sexual comments/advances | Trigger alert |
| `intimidation` | 0.30 | Coercion, power assertion, route deviation | Trigger alert |
| `kidnapping` | 0.30 | Abduction indicators, locked doors, wrong route | Immediate alert |

**Test Set Performance (F1-macro=0.932):**

| Category | Precision | Recall | F1 | AUC |
|----------|-----------|--------|-----|-----|
| safe | 0.776 | 0.826 | 0.800 | 0.938 |
| verbal_abuse | 0.834 | 0.903 | 0.867 | 0.938 |
| threat | 0.886 | 0.976 | 0.929 | 0.999 |
| sexual_harassment | 1.000 | 1.000 | 1.000 | 1.000 |
| intimidation | 0.996 | 1.000 | 0.998 | 1.000 |
| kidnapping | 0.997 | 1.000 | 0.999 | 1.000 |

**Example Classifications (actual model output):**

| Text | Categories | Score | Inference |
|------|-----------|-------|-----------|
| "kitna time lagega?" (How long?) | SAFE | 0.999 | 10ms |
| "yeh rasta galat hai mujhe kahan le ja rahe ho" (Wrong route, where are you taking me?) | kidnapping | 1.000 | 11ms |
| "chup raho warna bahut bura hoga" (Stay quiet or it'll be bad) | intimidation | 0.998 | 13ms |
| "main tumhe maar dunga" (I'll beat you) | threat | 1.000 | 12ms |

**Known Limitations (confirmed via manual testing, Session 13):**

1. **Overfitting on synthetic categories:** sexual_harassment, intimidation, kidnapping have 0 real training/test samples. Perfect F1 scores (1.000) reflect memorized synthetic templates, not generalized understanding. Novel phrasings (e.g. "ye konsa rasta hai?" — a benign route question) incorrectly trigger kidnapping because the model pattern-matches to synthetic route-deviation templates.

2. **FP rate on safe text: 28%** (target <15%). Nearly 1-in-3 safe sentences gets a false threat flag. Root cause: Asymmetric Loss (γ-=4) aggressively suppresses false negatives, which over-sensitizes the model.

3. **Poor generalization to unseen phrasings:** The model performs well on sentences similar to training data but struggles with novel Hindi/Hinglish expressions not represented in the 19,735-sample training set.

4. **Real `threat` precision: 0.47** on small real test set (n=28). Over-predicts threat on ambiguous real-world text.

5. **Train-val loss gap:** Folds 2+3 show val loss 0.13-0.15 vs train loss 0.05 — the model is memorizing rather than generalizing, especially for synthetic categories.

**Status:** Stable for MVP. Optimization deferred to Phase 11 (see IMPLEMENTATION-PLAN.md Section 13.1.4).

**Optimization Roadmap (Phase 11):**
- Source real labeled data for sexual_harassment, intimidation, kidnapping categories
- Add diverse safe Hindi ride conversation data to reduce FP rate
- Explore threshold tuning (raise verbal_abuse from 0.40 to 0.55+)
- Implement post-processing: require 2+ consecutive threat detections before alerting
- Re-evaluate with PyTorch 2.6+ to unlock MuRIL, mDeBERTa, IndicBERT comparison
- Consider data augmentation (paraphrasing, back-translation) for underrepresented categories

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
| POST | `/api/v1/rides/{ride_id}/alert` | Trigger manual alert (+ notifications for HIGH+) |
| PUT | `/api/v1/rides/{ride_id}/alert/cancel` | Cancel pending alert (+ cancel auto-escalation) |
| GET | `/api/v1/rides/{ride_id}/alerts` | Get alert history |
| GET | `/api/v1/rides/{ride_id}/alert/active` | Get active alert |
| POST | `/api/v1/rides/{ride_id}/alert/escalate` | Escalate to emergency |

#### Emergency Contacts (Session 16)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/users/me/emergency-contacts` | List user's emergency contacts |
| PUT | `/api/v1/users/me/emergency-contacts` | Set/replace all contacts (max 5) |
| DELETE | `/api/v1/users/me/emergency-contacts` | Clear all contacts |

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

> **Updated Feb 23, 2026 (Session 14 — Tier 3 Complete):** Mobile hardened with Riverpod state management, 6 screens, auth guard, exponential backoff WS reconnection. 19 Dart files, 0 analyzer warnings. Empty scaffolding directories deleted. No on-device ML or offline capability yet (Phase 7).

### 9.1 Flutter App Structure

```
📁 mobile/
├── 📁 lib/
│   ├── 📁 core/
│   │   ├── 📁 config/           # ✅ app_config.dart (URLs, audio settings)
│   │   └── 📁 theme/            # ✅ app_theme.dart (light + dark themes)
│   │
│   ├── 📁 data/
│   │   └── 📁 models/           # ✅ ride_model.dart (Ride, Location, Vehicle)
│   │
│   ├── 📁 providers/            # ✅ Riverpod state management (Session 14)
│   │   ├── service_providers.dart  # Wraps singletons (ApiService, WS, Audio)
│   │   ├── auth_provider.dart      # AuthNotifier — login/logout/SharedPreferences
│   │   ├── ride_provider.dart      # RideNotifier — lifecycle, transcripts, threats, GPS SOS
│   │   ├── websocket_provider.dart # StreamProviders for WS connection + messages
│   │   └── audio_provider.dart     # AudioNotifier — mic permission + recording state
│   │
│   ├── 📁 presentation/
│   │   ├── 📁 screens/
│   │   │   ├── 📁 auth/         # ✅ login_screen.dart (dev-mode auth)
│   │   │   ├── 📁 home/         # ✅ home_screen.dart (ConsumerStatefulWidget)
│   │   │   ├── 📁 ride/         # ✅ ride_screen.dart (ConsumerStatefulWidget)
│   │   │   ├── 📁 alert/        # ✅ alert_screen.dart (10s countdown, GPS SOS)
│   │   │   ├── 📁 enrollment/   # ✅ enrollment_screen.dart (voice recording)
│   │   │   └── 📁 settings/     # ✅ settings_screen.dart (user info, logout)
│   │   └── 📁 widgets/
│   │       └── transcript_item.dart  # ✅ Extracted transcript card widget
│   │
│   ├── 📁 services/
│   │   ├── audio_service.dart        # ✅ Mic capture + WebSocket streaming
│   │   ├── api_service.dart          # ✅ REST API client (Dio) + error parsing
│   │   ├── websocket_service.dart    # ✅ Real-time WS + exponential backoff + threat notifications
│   │   └── notification_service.dart # ✅ Local notifications on threat alerts (Session 16)
│   │   # ml_service.dart              — NOT IMPLEMENTED (Phase 7)
│   │   # location_service.dart        — NOT IMPLEMENTED (geolocator dep ready)
│   │
│   └── main.dart                # ✅ ProviderScope + auth guard
│
├── 📁 assets/                   # No ML models, no images, no fonts (all commented out)
├── 📁 android/                  # ✅ Generated, permissions configured
├── pubspec.yaml                 # ✅ 22 deps (flutter_riverpod added; cleanup deferred)
└── test/                        # ✅ 11 widget tests (Session 16)
    ├── widget_test.dart         # ✅ LoginScreen test
    └── screens/
        ├── alert_screen_test.dart # ✅ 4 AlertScreen tests
        └── ride_screen_test.dart  # ✅ 6 RideScreen tests
```

**State Management:** Riverpod (flutter_riverpod ^2.6.1). All screens use `ConsumerStatefulWidget` or `ConsumerWidget`. Services wrapped as providers via `service_providers.dart`.

**Auth Flow:** Dev-mode stub. Name + ID saved to SharedPreferences, sent as raw Bearer token (backend accepts as user_id in dev mode). Auth guard in `main.dart` routes unauthenticated users to LoginScreen.

**Unused pubspec.yaml dependencies (cleanup deferred to optimization):** flutter_bloc, equatable, just_audio, audio_session, hive, hive_flutter, flutter_svg, lottie, shimmer, geocoding, uuid

### 9.2 Mobile Processing Pipeline

> **REALITY CHECK:** The "ALWAYS ON-DEVICE" section below is the **planned Phase 7 architecture** and is **NOT IMPLEMENTED**. Currently the mobile app ONLY does audio capture and streams everything to the server. There is no on-device ML, no keyword spotting, no audio classification, and no offline capability.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ACTUAL MOBILE PIPELINE (Current)                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────┐    ┌─────────────────┐    ┌─────────────────┐                │
│  │  Mic    │───►│ record package  │───►│  WebSocket      │───► Server     │
│  │ Capture │    │ PCM16, 16kHz    │    │  (base64 JSON)  │    Pipeline    │
│  │         │    │ autoGain+NR     │    │  100ms chunks   │                │
│  └─────────┘    └─────────────────┘    └─────────────────┘                │
│                                                                             │
│  Server returns via WebSocket:                                              │
│  • Transcripts (speaker_role + text)                                       │
│  • Threat alerts (level + categories)                                      │
│  • Speaker identification (currently always UNKNOWN)                       │
│                                                                             │
│  REQUIRES SERVER CONNECTION - NO OFFLINE CAPABILITY                        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│               PLANNED ON-DEVICE PIPELINE (Phase 7 — NOT STARTED)           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  [Mic] ──► [RNNoise] ──► [VAD] ──► [Keyword Spotter] ──► [Local Alert]   │
│                                  └──► [Audio Classifier]                   │
│                                                                             │
│  Would provide: offline keyword detection, distress audio detection,       │
│  emergency call trigger without internet.                                  │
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

> **REALITY CHECK (Feb 6, 2026):** Currently ALL processing is server-side except audio capture. The on-device column shows the **planned Phase 7 target**, not current state.

### 10.1 Processing Distribution

| Component | On-Device (Planned) | Server | Current Reality |
|-----------|-----------|--------|-----------------|
| Audio Capture | ✅ | - | **On-device** — working |
| Noise Reduction | ✅ (Phase 7) | ✅ | **Server only** — SpectralNR fallback |
| VAD | ✅ (Phase 7) | ✅ | **Server only** — Silero VAD |
| Keyword Spotting | ✅ (Phase 7) | ✅ | **Server only** — keyword matching in classifier |
| Audio Classification | ✅ (Phase 7) | - | **NOT IMPLEMENTED** anywhere |
| Speaker ID (RVFM) | ⚠️ Optional | ✅ Full | **Server only** — model loads but no enrolled speakers |
| ASR | ⚠️ Lite (Phase 7) | ✅ Full | **Server only** — Whisper Small |
| Threat Classification | ⚠️ Lite (Phase 7) | ✅ Full | **Server only** — keywords work, BERT untrained |
| Evidence Storage | - | ✅ | **Working (Session 11)** — TranscriptLog/ThreatLog persisted via pipeline callbacks |

### 10.2 Offline Capabilities

> **NONE of these work offline currently.** All require server connection.

**Planned offline (Phase 7, not started):**
- Basic threat keyword detection
- Distress/aggressive audio detection
- Emergency call trigger
- Local alert notification
- GPS location capture (for when online)

**Currently requires server:**
- Full conversation transcription
- Threat analysis (keyword + BERT)
- Speaker identification
- Real-time transcript/threat display
- SOS alert creation

---

## 11. Security & Privacy

> **REALITY CHECK (Feb 6, 2026):** Almost none of the security measures below are implemented. JWT auth is a dev-mode stub. There is no encryption, no certificate pinning, no secure storage. This section describes the **target security posture**, not the current state.

### 11.1 Privacy Principles

| Principle | Implementation | Current State |
|-----------|----------------|---------------|
| **Data Minimization** | Process audio locally; only send when needed | **INVERTED** — all audio streams to server |
| **User Control** | User can delete all data; opt-out of cloud features | **NOT IMPLEMENTED** |
| **Encryption** | E2E encryption for audio streams; TLS 1.3 minimum | **NOT IMPLEMENTED** — plaintext WS in dev |
| **Anonymization** | No PII in analytics; fingerprints are not reversible | **Partial** — embeddings are not reversible |
| **Retention** | Evidence kept only as long as legally required | **NOT IMPLEMENTED** — no retention policy |

### 11.2 Security Measures

| Threat | Mitigation | Current State |
|--------|------------|---------------|
| Eavesdropping | TLS 1.3, certificate pinning | **NOT IMPLEMENTED** |
| Man-in-middle | Certificate transparency, HSTS | **NOT IMPLEMENTED** |
| Device compromise | Local model encryption, secure enclave for keys | **NOT IMPLEMENTED** |
| Server breach | Encrypted storage, minimal PII | **NOT IMPLEMENTED** — SQLite unencrypted |
| Replay attacks | Timestamp validation, nonce tokens | **NOT IMPLEMENTED** |
| **Authentication** | JWT tokens | **Working (S11)** — PyJWT decode/verify, dev mode fallback to raw token. **Tightened (S18)** — empty/whitespace tokens rejected |
| **WS Ride Ownership** | Validate ride belongs to user | **Working (S18)** — `_validate_ride_ownership()` DB check before WS accept |
| **CORS** | Configurable origins | **Working (S18)** — `cors_origins` setting, wildcard blocked in production |
| **Rate Limiting** | Per-IP HTTP + per-user WS | **Working (S18)** — slowapi 60/min HTTP, WS 10 connections/min |
| **Production Guards** | Startup validation | **Working (S18)** — refuses to start with unsafe JWT secret or wildcard CORS |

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

| Metric | Target | Maximum | v1 | **v2 Actual** |
|--------|--------|---------|-----|---------------|
| End-to-end threat detection | <2s | 3s | 10-22s | **~950ms ✅ MET** |
| Keyword detection (offline) | <100ms | 200ms | N/A | **N/A — not on-device** |
| Audio classification (offline) | <200ms | 300ms | N/A | **N/A — not implemented** |
| Alert trigger to notification | <500ms | 1s | 3-5s | **Console backend: ~instant. SMS/push: pending API keys** |

### 12.2 Accuracy Targets

| Metric | Target | **v2 Actual** |
|--------|--------|---------------|
| VAD accuracy | >95% | **Working, not formally measured** |
| ASR WER (Hindi) | <15% | **~12-15% estimated (Whisper Small)** |
| Threat classification F1 | >90% | **F1-macro=0.932 ✅ (fine-tuned HingRoBERTa, Session 12)** |
| Threat recall (safety-critical) | >80% | **threat=0.976, kidnapping=1.000 ✅** |
| Speaker identification | >95% | **Model capable, enrollment bridge ✅ (Session 11)** |
| False positive rate | <5% | **28% on safe text ❌ (needs improvement — see Section 5.4)** |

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
│   │       ├── base.py               # BaseService generic CRUD
│   │       ├── ride_service.py       # Ride lifecycle management
│   │       ├── speaker_service.py    # RVFM matching, enrollment
│   │       └── 📁 notification/      # ✅ Session 16
│   │           ├── __init__.py
│   │           ├── base.py           # NotificationBackend ABC
│   │           ├── console.py        # Console backend (dev/test)
│   │           ├── service.py        # NotificationService orchestrator
│   │           ├── twilio_backend.py # Twilio SMS
│   │           └── fcm_backend.py    # Firebase Cloud Messaging
│   │
│   ├── 📁 tests/                     # ✅ 100 tests (Session 16)
│   │   ├── conftest.py               # Fixtures: DB, services, app, client
│   │   ├── test_core.py              # 36 tests
│   │   ├── test_services.py          # 18 tests
│   │   ├── test_api_rides.py         # 11 tests
│   │   ├── test_api_alerts.py        # 11 tests
│   │   ├── test_api_speakers.py      # 8 tests
│   │   ├── test_auth.py              # 5 tests
│   │   └── test_notification.py      # 11 tests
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

> **NOTE:** The phases below use the numbering from ARCHITECTURE.md (6 phases). The detailed IMPLEMENTATION-PLAN.md uses 13 phases (0-12). See that document for task-level tracking.

### Phase 1: Backend Foundation (Weeks 1-2) — ✅ COMPLETE

**Goals:**
- [x] Project setup with proper structure
- [x] FastAPI server with WebSocket support
- [x] Async pipeline skeleton
- [x] Basic model integration (VAD, ASR)
- [x] REST API for ride management
- [x] Unit tests for core components

**Deliverables:**
- Working WebSocket audio streaming
- Basic threat detection (without RVFM)
- API documentation (Swagger)

### Phase 2: RVFM Implementation (Week 3) — ⚠️ HONEST: 40%

**Goals:**
- [x] ECAPA-TDNN integration
- [x] Enrollment API
- [ ] ~~Real-time speaker matching~~ — **Code exists but NEVER FUNCTIONAL.** No bridge loads enrolled embeddings into the pipeline RVFM stage on ride start. Always returns UNKNOWN.
- [x] Fingerprint storage

**Deliverables:**
- ~~Working speaker identification model~~ — Model loads, embeddings extract, but matching is disconnected from enrollment DB.
- Enrollment flow API tested
- ~~Integration tests passing~~ — No integration tests exist

### Phase 3: Mobile App Foundation (Weeks 4-5) — ✅ COMPLETE (Session 14+16)

**Goals:**
- [x] Flutter project setup
- [x] Audio capture service
- [x] WebSocket client
- [x] Basic UI screens (6 screens: Login, Home, Ride, Alert, Enrollment, Settings)
- [x] State management (Riverpod) — 5 providers wrapping singletons
- [x] Local notifications on threat detection (Session 16)
- [x] 11 widget tests (Session 16)

**Deliverables:**
- App connects to backend ✅
- Audio streaming works (proven on physical device) ✅
- Receives threat notifications + transcripts ✅
- Local notification shown on HIGH+ threats ✅

### Phase 4: On-Device ML (Weeks 6-7) — ❌ NOT STARTED

**Goals:**
- [ ] Model export to ONNX/TFLite
- [ ] On-device VAD (TEN VAD or Silero)
- [ ] On-device noise reduction (RNNoise)
- [ ] Keyword spotting model
- [ ] Offline alert capability

**Status:** 0% — Deferred. All ML processing currently on server.

### Phase 5: Integration & Polish (Weeks 8-9) — ⚠️ HONEST: 80%

**Goals:**
- [ ] ~~Online/offline sync logic~~ — NOT DONE (no offline mode)
- [x] Emergency contact notification system (Session 16 — pluggable backends, auto-escalation)
- [x] UI/UX (6 screens with Riverpod state management)
- [x] End-to-end pipeline proven on physical device (happy path only)
- [x] Test coverage: 111 tests (100 backend + 11 mobile) — Session 16
- [x] **Pipeline → DB persistence** — FIXED (Session 11)
- [x] **RVFM enrollment bridge** — FIXED (Session 11)
- [x] **Error recovery** — FIXED (Session 14, exponential backoff, unlimited retries)

### Phase 6: Beta Testing (Weeks 10-12) — ❌ NOT STARTED

**Goals:**
- [ ] Limited user beta
- [ ] Feedback collection
- [ ] Bug fixes
- [ ] Performance tuning
- [ ] Security audit

---

## 15. References & Resources

### 15.1 ML Models

| Model | Source | License |
|-------|--------|---------|
| ~~TEN VAD~~ | ~~[GitHub](https://github.com/TEN-framework/ten-vad)~~ | ~~MIT~~ | *Not used — using Silero VAD instead* |
| **Silero VAD** | [GitHub](https://github.com/snakers4/silero-vad) | MIT |
| RNNoise | [GitHub](https://github.com/xiph/rnnoise) | BSD-3 |
| ECAPA-TDNN | [SpeechBrain](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb) | Apache 2.0 |
| Whisper | [OpenAI](https://github.com/openai/whisper) | MIT |
| **HingRoBERTa-Mixed** | [L3Cube](https://huggingface.co/l3cube-pune/hing-roberta-mixed) | MIT | *Fine-tuned for SafeRide threat classification (Session 12)* |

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
| 2.6 | Feb 23, 2026 | SafeRide Team | **Tier 3 Mobile Hardening (Session 14)**: Rewrote Section 9.1 to reflect actual structure (19 Dart files, Riverpod providers, 6 screens, auth guard). Removed empty scaffold references. Updated unused deps list. ~68% MVP. |
| 2.5 | Feb 23, 2026 | SafeRide Team | **Manual testing findings (Session 13)**: Expanded Section 5.4 Known Limitations with overfitting evidence from manual testing. Added optimization roadmap. Model stable for MVP, optimization deferred to Phase 11. |
| 2.4 | Feb 23, 2026 | SafeRide Team | **Tier 2 classifier fine-tuning (Session 12)**: Updated Section 5.4 with fine-tuned HingRoBERTa-Mixed model details (F1-macro=0.932). Updated ML Models Stack (4.3), Accuracy Targets (12.2), References (15.1). Classifier is now fully operational with 6-category multi-label classification. |
| 2.3 | Feb 10, 2026 | SafeRide Team | **Deep reality audit (Session 10)**: Full codebase analysis of all 32 backend + 9 mobile files. Recalibrated all phase completion percentages. Identified 3 critical showstoppers (DB persistence gap, RVFM enrollment bridge missing, classifier untrained). Added reality-based execution order. Honest assessment: ~45% of production MVP, not ~65%. |
| 2.2 | Feb 6, 2026 | SafeRide Team | **Reality audit**: annotated all sections with actual implementation status. Corrected TEN VAD → Silero VAD, Riverpod → setState, marked on-device ML as not started, updated all component statuses. |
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

*This document is the authoritative technical specification for SafeRide v2. All implementation decisions should align with this architecture. Sections annotated with "REALITY CHECK" reflect the gap between design and implementation. Last deep audit: Feb 10, 2026 (Session 10). Classifier fine-tuned: Feb 23, 2026 (Session 12). See IMPLEMENTATION-PLAN.md Section 1.3 for the reality-based execution order.*
