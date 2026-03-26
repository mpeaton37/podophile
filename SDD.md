# Podophile - Software Design Document 

**Project Name:** Podophile  
**Version:** 1.0 (Prototype)  
**Date:** March 2026  
**Author:**  mpeaton   
**Status:** Working Draft   

---
# 1. Introduction

## 1.1 Purpose

Podophile is a real-time AI-powered live performance tool for guitarists. It listens to you playing a recognizable melody or hook from a datastore audio clips, automatically detects it, and instantly triggers or generates an appropriate backing track (drums, bass, keys, etc.).

This enables free improvisation with minimal interaction — ideally a single foot pedal.

The system is designed to feel like a responsive musical collaborator rather than a strict classifier, prioritizing musical continuity, responsiveness, and playability.

#### Podofile := a pedal that loves your feet, and your audiences feet... 

## 1.2 Scope (Refined Guidance)

The system is intended to support a broad range of recognizable hooks, but development will proceed incrementally:

- Initial implementation will use a **small curated set of simple hooks**
- The system should be designed to **scale to broader libraries without architectural changes**
- Performance should degrade gracefully rather than fail catastrophically

**Design philosophy:**  
> Favor robustness and musical usability over exhaustive coverage.

### In Scope
- Real-time guitar audio input (including distortion)
- Melody/hook recognition from a predefined song library
- Automatic backing track triggering/generation
- Tempo and key following
- Single foot-pedal control
- Fully local/offline operation
- Hybrid backing: pre-made stems + lightweight generative
- Integration with `stateest.so`

### Out of Scope (Phase 1)
- Full multi-instrument recording
- Cloud-based large language model music generation
- Mobile app UI
- Commercial licensing of copyrighted full tracks

## 1.3 Definitions

- Hook — Recognizable melody segment  
- CQT — Constant-Q Transform  
- DTW — Dynamic Time Warping  
- MVP — Minimum Viable Product  
- RT — Real-time  

## 1.4 References

- Libraries: Basic Pitch, CREPE, Essentia, Librosa, Pedalboard, Torch, Rubber Band, FAISS  
- Hardware: Raspberry Pi guitar pedals, USB foot pedals  
- Custom library: `stateest.so`  

---

# 2. System Overview

Podophile operates as a real-time adaptive audio system:

1. Continuous listening and feature extraction  
2. Joint recognition + tracking of musical intent  
3. State-driven accompaniment generation  

## Key Principle

Recognition and temporal tracking are treated as a **unified estimation problem**, enabling:

- Track-before-detect strategies
- Continuous confidence accumulation
- More stable behavior under noisy/distorted input

## High-Level Flow

```mermaid
flowchart LR
    Guitar[Guitar Audio In]
    --> AudioIO[Audio I/O]
    --> Features[Feature Extractor]
    --> Estimation[Estimation Module<br/>Recognition + Tracking] 
    Estimation[Estimation Module<br/>Recognition + Tracking] --> Transcriber[Melody Transcriber]
    Features[Feature Extractor] --> Matcher[Hook Matcher]
    Transcriber[Melody Transcriber] --> Backing[Backing Generator / Loader]
    Estimation[Estimation Module<br/>Recognition + Tracking] --> Backing[Backing Generator / Loader]
    Backing[Backing Generator / Loader] --> Mixer[Mixer]
    Matcher[Hook Matcher]
    Matcher[Hook Matcher] --> Backing[Backing Generator / Loader]
    State[State Machine + Foot Pedal] --> Mixer[Mixer]
    --> Output[Audio Out]
```

---

# 3. System Architecture

## 3.1 Architectural Style

- Modular real-time pipeline
- Python 3.12+ (control + orchestration)
- Native / compiled components for critical paths
- Shared library integration (`stateest.so`)

## 3.2 Updated Processing Model

The system combines recognition and tracking into a single estimation stage:

```text
Audio → Features → Estimation (Recognition + Tracking) → State Machine → Backing → Mix
```

The estimation module:

- Maintains temporal continuity
- Produces confidence-weighted hypotheses
- Outputs both identity (**what**) and position (**where**)

## 3.3 High-Level Components
```mermaid
flowchart TD
    subgraph Input["Input"]
        Guitar[Guitar Audio]
        Pedal[Foot Pedal]
    end

    subgraph Processing["Processing Pipeline"]
        AudioIO[Audio I/O]
        Features[Feature Extraction]
        Recognition[Melody Recognition]
        Estimation["Unified Estimation & Tracking"]
        StateMachine[State Machine]
        BackingEngine[Backing Engine]
    end

    subgraph Output["Output"]
        Mixer[Audio Mixer]
        Out[Audio Out]
    end

    Guitar --> AudioIO
    AudioIO --> Features
    Features --> Recognition
    Recognition --> Estimation
    Estimation --> StateMachine
    Pedal --> StateMachine
    StateMachine --> BackingEngine
    BackingEngine --> Mixer
    AudioIO --> Mixer
    Mixer --> Out
 ```

## 3.4 Core Components

1. **Audio Interface Layer**  
2. **Feature Extraction Module**  
3. **Estimation Module** (Recognition + Tracking unified) 
4. **Melody Recognition**  
5. **State Machine & Control**  
6. **Backing Engine**  
7. **Mixer & Output**  

---

# 4. State Machine (Formalized)

The state machine is the central behavioral controller and must prioritize stability and musical usability.

## 4.1 Design Goals

- Avoid rapid oscillation between states
- Handle uncertain recognition gracefully
- Support user override via foot pedal
- Maintain musical continuity during transitions

## 4.2 States

### Idle
- System inactive
- No detection or backing

### Armed
- Listening for potential hooks
- Low threshold for candidate generation

### Candidate
- A potential hook is being detected
- Confidence is accumulating over time
- No backing yet

### Locked
- Hook is confirmed with sufficient confidence
- System commits to interpretation

### Playing
- Backing track is active
- System tracks tempo/position continuously

### Recovery
- Tracking confidence degraded
- Attempts to re-align without immediately dropping backing

### Override
- Foot pedal forces a manual transition such as start, stop, reset, or bypass

## 4.3 State Diagram

```mermaid
stateDiagram-v2
    [*] --> Idle

    Idle --> Armed: pedal arm / auto-arm
    Armed --> Candidate: initial match
    Candidate --> Armed: confidence decays
    Candidate --> Locked: threshold + stability met
    Locked --> Playing: backing engaged

    Playing --> Recovery: tracking confidence drops
    Recovery --> Playing: re-acquired
    Recovery --> Armed: tracking lost / reset

    Armed --> Override: pedal override
    Candidate --> Override: pedal override
    Locked --> Override: pedal override
    Playing --> Override: pedal override
    Recovery --> Override: pedal override

    Override --> Idle: stop / bypass
    Override --> Armed: re-arm
    Override --> Playing: force start

    Playing --> Idle: stop
    Armed --> Idle: disarm
```

## 4.4 Transition Logic View

```mermaid
flowchart TD
    I[Idle] -->|pedal arm / auto-arm| A[Armed]
    A -->|initial match| C[Candidate]
    C -->|confidence threshold + temporal stability| L[Locked]
    C -->|confidence decays| A
    L -->|backing engaged| P[Playing]
    P -->|tracking confidence drops| R[Recovery]
    R -->|re-acquired| P
    R -->|tracking lost / reset| A

    I -. pedal override .-> O[Override]
    A -. pedal override .-> O
    C -. pedal override .-> O
    L -. pedal override .-> O
    P -. pedal override .-> O
    R -. pedal override .-> O

    O -->|stop / bypass| I
    O -->|re-arm| A
    O -->|force start| P
```

## 4.5 Confidence-Driven Behavior

All transitions are governed by continuous confidence signals:

- Match confidence
- Temporal alignment confidence
- Feature reliability

Recommended techniques:

- Hysteresis thresholds
- Multi-frame confirmation
- Confidence decay over time

---

# 5. Backing Engine (Phased Design)

## Phase 1 (MVP)
- Pre-rendered stems
- Time-stretch and pitch-shift

## Phase 2
- Adaptive arrangement (sections, dynamics)

## Phase 3
- Lightweight generative accompaniment

---

# 6. Data Design

- **Hook database:** JSON + FAISS
- **Config:** thresholds, mappings, model paths
- **Estimator config:** parameters for unified tracking/recognition
- **Library integration:** `stateest.so` path and runtime parameters

## Project Structure

```mermaid
flowchart TD
    root[Podophile Project Root]
    root --> src[src/]
    root --> lib[lib/]
    root --> db[db/]
    root --> config[config.yaml]
    root --> tests[tests/]
    root --> docs[docs/]

    subgraph src["src/ - Source Code"]
        audio[audio_io.py]
        features[features.py]
        estimator[estimator.py]
        state[state_machine.py]
        backing[backing.py]
        main[main.py]
    end

    subgraph lib["lib/ - Shared Libraries"]
        so[stateest.so]
    end

    subgraph db["db/ - Data"]
        hooks[hooks/]
    end

    subgraph docs["docs/"]
        sdd[SDD.md]
    end
```

---

# 7. Non-Functional Requirements

- Latency target: **< 200 ms** (goal **< 150 ms**)
- Real-time safe processing
- Robust to distortion and expressive playing
- Graceful degradation under uncertainty

---

# 8. Implementation Guidance

## 8.1 Real-Time Constraints

- Audio thread must remain non-blocking
- No dynamic allocation in callback
- Use queues between stages

## 8.2 Confidence Propagation

The system should propagate confidence alongside data:

- Feature confidence
- Estimation confidence
- Tracking stability

---

# 9. Implementation Roadmap
Phase 0: Basic audio I/O + feature extraction + simple generation 
Phase 1: Melody matching + foot pedal + simple backing triggers  
Phase 2: Integrate stateest.so (feature tracking) 
Phase 3: Full tempo/key sync and optimization + adaptive generation 


# 10. Risks and Mitigations (Updated)

| Risk | Mitigation |
|------|------------|
| False positives | Multi-frame confirmation + hysteresis |
| Latency | Profiling + model optimization |
| Tracking instability | Unified estimation + recovery state |
| Over-generalization | Start with curated hook set |

---
