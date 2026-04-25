
# THIC MIDI Interface Specification

**Version:** 1.0  
**Date:** April 24, 2026  
**Project:** THIC (Thickening Intelligent Guitar Processor) on Daisy Seed  
**Partner System:** Podophile (note/chord/key detection on Linux)

## Overview

THIC receives high-level musical state from Podophile via USB MIDI (routed through the Mac).  
THIC performs low-latency real-time audio thickening on the guitar signal using the received musical information.

## MIDI Channel
- **Channel 1** (default)

## Message Types Supported

### 1. Note On / Note Off (Primary Pitch Control)

| Message     | Status Byte | Data 1 (Note) | Data 2 (Velocity) | Behavior on THIC |
|-------------|-------------|---------------|-------------------|------------------|
| **Note On** | `0x90`      | MIDI note (0-127) | > 0            | Set root frequency for harmonic series |
| **Note Off**| `0x80` or `0x90` with vel=0 | MIDI note     | 0                 | Stop harmonic generation |

- Frequency calculation: `freq = 440.0 * 2^((note - 69)/12.0)`
- THIC uses this root frequency to generate a 5-oscillator harmonic series (with special 1.5× perfect fifth).

### 2. Control Change (CC) Messages

| CC Number | Purpose                        | Range     | Recommended Use |
|-----------|--------------------------------|-----------|-----------------|
| **1**     | Harmony / Wet Level            | 0–127     | Overall strength of added harmonics |
| **20**    | Chord Root (optional)          | 0–11      | Future chord-aware processing |
| **21**    | Chord Quality / Mode           | 0–11      | Future extensions |
| **22**    | Confidence / Expression        | 0–127     | Dynamic harmonic intensity |

### 3. Recommended Sending Strategy (from Podophile)

- Send **Note On** when a stable new note is detected (with hysteresis / debouncing).
- Send **Note Off** when note ends or pitch changes significantly.
- Send **CC1** periodically (or on change) for overall thickening amount.
- Use reasonable velocity (e.g. 80–110) or map from input amplitude.

## Current THIC Behavior (v1)

- Generates 5 sine oscillators based on received root frequency.
- Special treatment for perfect fifth (1.5×).
- Applies gentle low-pass filtering on harmonic layer for warmth.
- Dry guitar signal is always passed through.
- Physical potentiometer on A0 acts as master wet level (fallback / override).

## Future Extensions (Planned)

- Chord-aware harmonic voicings
- Mode/key-based scale filtering
- Tempo-synced modulation
- Multiple simultaneous notes (limited polyphony)

## Connection Notes

- Daisy appears as **"Daisy Seed Built In"** in macOS MIDI devices.
- Use MIDI Channel 1.
- Low latency expected (<20 ms end-to-end is realistic).

---

You can save this as `docs/THIC_MIDI_Interface.md` (or similar) in your Podophile repo.

Would you like me to also create:
1. A matching **Podophile-side sending module** template?
2. An updated THIC version with more CC mappings?
3. A version history / changelog section?
