# Podophile - Software Design Document

Project Name: Podophile
Version: 1.0 (Prototype)
Date: March 2026
Author: Grok (primary technical author) with mpeaton (idea originator and domain expert)
Status: Draft – Ready for Implementation

1. Introduction

1.1 Purpose
Podophile is a real-time AI-powered live performance tool for guitarists. It listens to you playing a recognizable melody or hook from popular songs/covers, automatically detects it, and instantly triggers or generates an appropriate backing track (drums, bass, keys, etc.). This lets you improvise freely on top with minimal input — ideally just a single foot pedal.

The name Podophile is tongue-in-cheek: guitarists already love pedals, and it playfully nods to “pedal + audiophile” for a foot-controlled smart AI pedal that becomes your on-stage backing band.

The goal is a low-latency, portable, distortion-tolerant system that feels like having an intelligent band with you on stage or in the practice room.

1.2 Scope

In Scope:
- Real-time audio input from electric guitar (including distorted tones)
- Melody/hook recognition from a pre-defined library of popular songs
- Automatic triggering/generation of synchronized backing tracks
- Tempo and key following during improvisation
- Single foot-pedal control for state management
- Local/offline operation (no cloud dependency for core loop)
- Support for both pre-made stems/loops and lightweight generative accompaniment
- Integration point for custom state-estimation library (stateest.so)

Out of Scope (Phase 1):
- Full multi-instrument live recording
- Cloud-based large language model music generation
- Mobile app UI (focus on headless/pedalboard operation)
- Commercial licensing of copyrighted full tracks

1.3 Definitions, Acronyms and Abbreviations
- Podophile — AI Jam Assistant project name (tongue-in-cheek “pedal + audiophile”)
- Hook — Short recognizable melody segment (intro, riff, chorus)
- CQT — Constant-Q Transform
- DTW — Dynamic Time Warping
- MVP — Minimum Viable Product
- RT — Real-time

1.4 References
- Feasibility discussion on melody detection, backing generation, and existing tools
- Libraries: Basic Pitch, CREPE, Essentia, Librosa, Pedalboard, Torch, Rubber Band, FAISS
- Hardware: Raspberry Pi guitar pedals, USB foot pedals
- User’s pre-built state estimation library (stateest.so)

Note on Intellectual Property
The core concept of Podophile originated from mpeaton. This SDD and any assistance from Grok/xAI is provided as general technical guidance only. Any novel ideas contributed by mpeaton remain their intellectual property.

2. System Overview

Podophile is a real-time audio processing pipeline with three main phases:
1. Listening & Feature Extraction
2. Recognition & Decision
3. Accompaniment

High-Level Flow (Mermaid source - copy into mermaid.live if needed):

flowchart LR
    Guitar[Guitar Audio In] 
    --> AudioIO[Audio I/O]
    --> Features[Feature Extractor]
    --> Transcriber[Melody Transcriber]
    --> Matcher[Hook Matcher]
    
    Matcher --> State[State Machine + Foot Pedal]
    State --> Backing[Backing Generator / Loader]
    Backing --> Mixer[Mixer]
    Mixer --> Output[Audio Out]

The system runs in a continuous low-latency audio callback. A finite state machine manages modes: Idle, Listening, Playing, Transition.

3. System Architecture

3.1 Architectural Style
- Modular pipeline architecture optimized for real-time constraints.
- Core in Python 3.12+.
- Real-time audio via sounddevice / JACK/PipeWire.
- ML inference via quantized PyTorch.
- State estimation via pre-compiled stateest.so loaded from Python.

3.2 High-Level Components (Mermaid source):

flowchart TD
    subgraph Input["Input"]
        Guitar[Guitar Audio]
    end
    subgraph Processing["Processing Pipeline"]
        AudioIO[Audio I/O]
        Features[Feature Extraction]
        Recognition[Melody Recognition + stateest.so]
        StateMachine[State Machine + Foot Pedal]
        BackingEngine[Backing Engine]
    end
    subgraph Output["Output"]
        Mixer[Audio Mixer]
        Out[Audio Out]
    end
    Guitar --> AudioIO
    AudioIO --> Features
    Features --> Recognition
    Recognition --> StateMachine
    StateMachine --> BackingEngine
    BackingEngine --> Mixer
    Mixer --> Out

Main Components:
1. Audio Interface Layer — Low-latency guitar input + effects
2. Feature Extraction Module — Pitch, chroma/CQT, onset, beat tracking
3. Melody Recognition Module — Uses stateest.so for robust tracking on distorted guitar
4. State Machine & Control — Single foot pedal control
5. Backing Track Engine — Hybrid (stems or generative)
6. Mixer & Output — Live guitar + backing mix

4. Project Structure (Mermaid source):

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
        recognizer[recognizer.py]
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

5. Data Design
- Hook Database: JSON + FAISS index (in db/hooks/)
- Configuration: config.yaml (thresholds, model paths, stateest.so location, pedal mapping)
- State Estimator Config: Parameters passed to stateest.so

6. Non-Functional Requirements
- End-to-end latency: < 200 ms (target < 150 ms)
- Suitable for Raspberry Pi 5 or laptop
- Robust to distorted guitar signals
- Easy loading of stateest.so

7. Technology Stack
- Python 3.12 (core)
- stateest.so (shared library)
- Audio: sounddevice, numpy, librosa, essentia, pedalboard
- ML: quantized PyTorch
- Matching: FAISS
- Library loading: ctypes (preferred)
- Control: python-rtmidi or RPi.GPIO

8. Implementation Roadmap
Phase 0: Basic audio I/O + feature extraction
Phase 1: Melody matching + foot pedal + simple backing triggers
Phase 2: Integrate stateest.so for robust detection
Phase 3: Full tempo/key sync, hybrid backing, live optimization

9. Risks and Mitigations
- Latency → Profile and quantize models
- Recognition on distortion → Use stateest.so filtering
- Tempo drift → Continuous adaptive tracking
- Copyright → Start with generated/public-domain material

10. Final Note

