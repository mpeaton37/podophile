# Podophile
**Real-time Guitar Pitch Detection for THIC Harmonic Thickening Pedal**

Podophile transforms your guitar into a smart MIDI controller for the THIC pedal, delivering ultra-responsive harmonic thickening with musical intelligence and feel.

---

## 🚀 Features

- **Real-time guitar audio input** via JackTrip for ultra-low latency
- **YIN pitch detection** + 3-state lagged Kalman filter for smooth, accurate pitch tracking
- **Direct MIDI output** to THIC (Daisy Seed): Note On/Off and CC1 wet control
- **Configurable "bypass_state_machine" mode** for minimal-latency, THIC-only operation
- **Rock-solid Low E tracking** and fast response for leads, trills, and arpeggios
- **Fully config-driven**: tune features, MIDI, estimation, state machine, and recognition to your rig

---

## ⚡ Quick Start

1. **Install dependencies**
    ```bash
    pip install -r requirements.txt
    ```

2. **Connect your guitar and THIC pedal**
    - Audio input via JackTrip (see [JackTrip docs](https://jacktrip.org/))
    - THIC pedal (Daisy Seed) connected via MIDI

3. **Configure your setup**
    - Edit `config/config.yaml` and `config/hooks.yaml` as needed (see below)

4. **Run Podophile**
    ```bash
    python src/main.py
    ```

---

## 🛠️ Configuration

All behavior is controlled via YAML config files in the `config/` directory.

**Key options:**

```yaml
# config.yaml
audio_io:
  sample_rate: 48000
  block_size: 512
  device: "your_audio_device"

thic_midi:
  port_name: "Daisy Seed Built In"
  channel: 1
  default_velocity: 95
  cc1_wet_level: 90
  send_interval_ms: 60
  enabled: true
  bypass_state_machine: false   # Set true for direct, minimal-latency MIDI

estimation:
  kalman: true
  lag: 3

recognition:
  mode: "voting"
  note_confidence_threshold: 0.7

state_machine:
  hysteresis_frames: 4
  note_hold_min_frames: 2
```

- **bypass_state_machine:**  
  - `true`: Direct pitch-to-MIDI for THIC, lowest latency, no note gating.
  - `false`: Full musical state machine for intelligent triggering.

- **hooks.yaml:**  
  - Define custom hooks and musical triggers using notation (e.g., `E4`, `A2`, `G8`).

---

## 🎸 Current Performance

- **What works well:**
    - Lightning-fast, stable pitch tracking across the guitar range
    - Reliable Low E detection (no more dropouts!)
    - Expressive, musical MIDI output for THIC — trills, arpeggios, and leads feel natural
    - Seamless integration with Daisy Seed-based THIC pedal

- **Known limitations:**
    - Requires JackTrip for audio input (no direct ALSA/CoreAudio support yet)
    - Single-note detection focus (polyphonic support planned)
    - Some config changes require restart

---

## 📁 Project Structure

```
podophile/
├── src/          # Core application code
├── config/       # YAML configuration files
├── tests/        # pytest suite
├── scripts/      # Utilities and data generation
├── datasets/     # Raw audio datasets
├── docs/         # Design docs, use cases, etc.
├── README.md
└── requirements.txt
```

---

## 🛤️ Development Status & Roadmap

- **Stable:** Real-time single-note pitch-to-MIDI for THIC, with robust config and state machine
- **In Progress:** Duration-based hook selection, richer musical triggers, improved documentation
- **Planned:** Polyphonic detection, direct audio backend support, advanced generative backing

---

Plug in, play, and let Podophile make your THIC pedal truly listen.  
**For guitarists who want their effects to groove with them.**

---
