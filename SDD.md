# Podophile - Software Design Document

**Project Name:** Podophile  
**Version:** 1.0 (Prototype)  
**Date:** March 2026  
**Author:** Grok (primary technical author) with mpeaton (idea originator and domain expert)  
**Status:** Draft – Ready for Implementation

## 1. Introduction

### 1.1 Purpose
This Software Design Document outlines the architecture, components, data flows, and implementation details for Podophile — a real-time AI-powered live performance tool for guitarists.

Podophile listens to a guitarist playing a recognizable melody or hook from popular songs/covers, automatically detects it, and triggers or generates an appropriate backing track (drums, bass, keys, etc.) so the performer can improvise freely on top. The system runs with minimal user input — ideally controlled by a single foot pedal.

The name "Podophile" is intentionally tongue-in-cheek: guitarists already love pedals, and "pedal + audiophile" playfully nods to the foot-controlled nature of the device. It’s a smart AI pedal that listens to your playing and becomes your on-stage backing band.

The goal is a low-latency, portable, distortion-tolerant system that feels like having an intelligent band on stage or in the practice room — all triggered and controlled with your feet.

### 1.2 Scope

**In Scope:**
- Real-time audio input from electric guitar (including distorted tones)
- Melody/hook recognition from a pre-defined library of popular songs
- Automatic triggering/generation of synchronized backing tracks
- Tempo and key following during improvisation
- Single foot-pedal control for state management
- Local/offline operation (no cloud dependency for core loop)
- Support for both pre-made stems/loops and lightweight generative accompaniment
- Integration point for custom state-estimation library (pre-built stateest.so)

**Out of Scope (Phase 1):**
- Full multi-instrument live recording
- Cloud-based large language model music generation
- Mobile app UI (focus on headless/pedalboard operation)
- Commercial licensing of copyrighted full tracks (use public-domain, stems, or generated material)

### 1.3 Definitions, Acronyms and Abbreviations
- **Podophile** — AI Jam Assistant project name (tongue-in-cheek "pedal + audiophile")
- **Hook** — Short recognizable melody segment (intro, riff, chorus) used for song identification
- **CQT** — Constant-Q Transform (audio feature robust to timbre)
- **DTW** — Dynamic Time Warping (for melody sequence matching)
- **MVP** — Minimum Viable Product
- **RT** — Real-time

### 1.4 References
- Feasibility discussion on melody detection, backing generation, and existing tools (Positive Grid Spark, Duke, LyricJam Sonic)
- Libraries: Basic Pitch, CREPE, Essentia, Librosa, Pedalboard, Torch (quantized), Rubber Band, FAISS
- Hardware: Raspberry Pi guitar pedals, USB foot pedals
- User's pre-built state estimation library (stateest.so)

**Note on Intellectual Property**  
The core concept of Podophile (real-time hook-triggered song-specific backing with single-pedal control for live guitar improvisation) originated from mpeaton.   
This SDD and any related assistance from Grok/xAI are provided as general technical guidance only.   
Any novel ideas, specific use cases, or unique combinations contributed by mpeaton remain the intellectual property of mpeaton.   
xAI/Grok does not claim ownership over user-generated ideas or project concepts discussed in this conversation.

## 2. System Overview

Podophile operates as a real-time audio processing pipeline with three main phases:

1. Listening & Feature Extraction — Continuous audio capture and robust feature computation.
2. Recognition & Decision — Match extracted melody against hook database; determine song/section and confidence.
3. Accompaniment — Load/generate and mix backing track, synchronized to live tempo/key.

**High-Level Flow:**

