# Podophile Use Cases

**Project Name:** Podophile  
**Version:** 1.1 (Prototype – Use Cases)  
**Date:** March 2026  
**Author:** mpeaton  
**Status:** Living Document – Revise iteratively  

This document enumerates concrete use cases for Podophile, starting simple and progressing toward musically sophisticated behavior. It serves as a bridge between the high-level Software Design Document (SDD) and implementation priorities.

The system evolves from **hook-based triggering** (reliable, low-risk) toward **lightweight generative accompaniment** that responds to tonal center, chord, mode, tempo, and musical cues.

---

## Core Design Principles (Shared with SDD)

- Prioritize robustness and musical usability over exhaustive coverage.
- Maintain strict forward data flow where possible (Features → Recognition → Estimation → StateMachine → Backing).
- Use priors from Estimation and musicallity constraints to inform upstream components for efficiency.
- Support graceful degradation and real-time constraints (< 200 ms latency target).
- Enable incremental development: simple note/hook triggers first, then melodic/chord sequences, then cadence-modulated generation.

---

## Use Case 1: Single Prolonged Pre-determined Note Trigger (Simple Hook Selection)

**Description:**  
The guitarist plays and sustains one specific note (e.g., low E or A) for a short duration. Podophile detects the prolonged note, selects the associated backing track or stem set from a small library, and starts synchronized playback.

**Why start here:**  
- Low musical sophistication but excellent for testing and practicing the full pipeline (audio I/O, feature extraction, recognition, estimation, state machine, backing).
- Builds confidence in pitch detection (YIN) and stability logic.
- Easy to demo and iterate on false positives / hysteresis.

**Key Requirements:**
- Reliable prolonged-note detection (high pitch confidence + stability over multiple frames).
- Minimal hooks initially (e.g., LowE_riff → E2, A_section → A2).
- Backing starts with pre-rendered stems, time-stretched to estimated tempo.
- StateMachine transitions: Armed → Candidate → Locked → Playing.
- Foot pedal override support from day one.

**Success Metrics:**
- Near-100% accuracy on clean/sustained guitar notes (building on your test_guitar_notes.py).
- Stable backing trigger without oscillation.
- Low CPU usage (opportunity to prune uninformative features early).

**Implementation Notes:**  
Start with current Recognition (note detection + simple hook mapping) and Estimation (confidence + basic Kalman). This use case exercises the existing code with almost no changes.

---
## Use Case 2: Tempo adapatation

- Use a sequence of single notes (probably eigth notes) to establish tempo and key
- Adapt hooks to established tempo and key.

## Use Case 2: Melodic Sequence and Chord-Based Trigger

**Description:**  
The guitarist plays a short melodic phrase or chord sequence (e.g., a recognizable riff or I–V–vi–IV fragment). Podophile recognizes the pattern as a known hook or section, locks onto it, and triggers or switches to the appropriate backing material while tracking tempo and basic tonal center.

**Why this matters:**  
- Moves beyond single notes to actual musical phrases.
- Introduces sequence memory (recent_notes + voting) and early chord awareness.
- Prepares the ground for priors: once a melodic hook is detected, Estimation can provide pitch-range or note-set priors back to FeatureExtractor and Recognition for efficiency.

**Key Requirements:**
- Recognition layer that handles short sequences (extend current recent_notes / Counter logic or add lightweight DTW / n-gram matching later).
- Chord detection basics (e.g., most frequent pitch classes → simple triad or power-chord mapping).
- Estimation maintains tempo/phase + tonal center hypothesis.
- StateMachine supports Candidate → Locked transitions with multi-frame confirmation.
- Graceful handling of variations (slight bends, timing drift, distortion).

**Success Metrics:**
- Reliable detection of 4–8 note motifs or simple chord changes.
- Improved robustness via priors (e.g., narrow YIN range once inside a known hook).
- Backing can switch sections smoothly without dropping out.

**Implementation Notes:**  
Build on Use Case 1. Add prior passing (active_hook or expected_note_set) from Estimation to Recognition/Features. This is the natural next step after your current note/hook system.

---

## Use Case 3: Lightweight Generation Based on Common Musical Cadences

**Description:**  
Podophile detects or infers musical context (tonal center/key, current chord or progression fragment, mode, tempo/phase) and generates or modulates backing material in real time using simple cadences and harmonic rules rather than (or in addition to) fixed stems.

Examples of cadences/progressions to support:
- Perfect/Authentic (V → I)
- Plagal ("Amen") (IV → I)
- Half/Imperfect (ending on V)
- Common loops: I–IV–V, I–vi–IV–V (pop/50s), Andalusian (i–♭VII–♭VI–V), Axis progression (vi–IV–I–V), Mixolydian vamp, etc.


**Why this is the long-term goal:**  
- Enables true improvisation: the backing feels like a responsive collaborator instead of a pre-recorded track.
- Uses detected cues from Use Cases 1 & 2 to modulate generation (e.g., a sustained root note sets tonal center; a melodic sequence suggests chord changes).
- Keeps everything local/offline and low-latency (procedural generation + lightweight synth/MIDI rather than heavy ML initially).

**Key Requirements:**
- Estimation becomes a musical hypothesis tracker: maintains probabilities over tonal center, current chord, mode, tempo/phase.
- Multiple lightweight state machines or modulators inside Backing (one per instrument/role: drums locked to tempo, bass following chord roots, pads/arpeggios respecting scale/mode).
- Priors flow downward: expected pitch range, likely notes/chords bias FeatureExtractor and Recognition.
- Evidence (notes, onsets, pitch sequences) flows upward to update hypotheses.
- Hybrid output: blend pre-made stems with generated elements (e.g., stem drums + generated bass/pads).

**Success Metrics:**
- Coherent, musical backing that follows the guitarist’s harmonic and rhythmic intent.
- Smooth modulation when cues change (e.g., cadence resolution triggers a fill or section change).
- Low latency and CPU — generative logic stays simple (music theory rules first, small models later if needed).

**Implementation Notes:**  
- Estimation evolves into the core "tracker" holding multi-hypothesis musical state.
- Backing layer gains modular generators modulated by Estimation output.
- Start with rule-based generation (e.g., root-note bass, simple drum patterns at tracked tempo) before adding more advanced procedural or ML elements.
- TODO device some strategy for selection here. 

---

## Evolution Path & Prioritization

1. **Immediate (Prototype strengthening):**  
   Solidify Use Case 1 using existing code + minor prior-aware improvements. Ensure all guitar notes pass tests reliably.

2. **Short-term:**  
   Implement Use Case 2 (melodic/chord triggers) with lightweight priors flowing from Estimation.

3. **Medium-term:**  
   Extend Estimation to track tonal center + basic chords. Add simple cadence detection.

4. **Longer-term (Generative):**  
   Build Use Case 3 with modulated state machines in Backing. Introduce multi-hypothesis tracking for robustness during improvisation.

**Revision Guidelines:**  
- Update this document as new use cases or refinements emerge.
- Link back to SDD sections (e.g., State Machine, Estimation, Backing phased design).
- Keep entries focused on user experience + musical outcome, not just technical details.

---

**Next Steps Suggestion:**  
- Implement / refine Use Case 1 fully (single-note triggers).  
- Then add prior-passing infrastructure (Estimation → Recognition/Features).  
- Expand Recognition and Estimation for melodic sequences and basic chord awareness.  
- Finally, prototype simple cadence-based generation in Backing.

This document will grow with the project. Feel free to add, reorder, or split use cases anytime.

Last revised: March 2026