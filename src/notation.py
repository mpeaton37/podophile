# src/notation.py
"""
Simple ABC-inspired notation parser for Podophile.
Supports notes like E4, A2, G8, C#4, e2, etc.
Default unit length: L:1/8
"""

import re
import os
from typing import Dict, Optional


def get_config_path(filename: str = "hooks.yaml") -> str:
    """Return full path to a file in the config/ directory."""
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    return os.path.join(project_root, "config", filename)


def parse_note(notation: str) -> Optional[Dict]:
    """
    Parse ABC-style note: E4, A2, G8, C#4, e2, etc.
    Returns dict with pitch info and duration in beats.
    """
    if not notation:
        return None

    notation = notation.strip().upper()

    # Fixed: properly escape the ] inside the character class
    match = re.match(r'^([A-G][#B]?)([,\']*)(\d*)$', notation)
    if not match:
        return None

    pitch_class, octave_mod, duration_str = match.groups()

    # Base frequency (A4 = 440 Hz)
    NOTE_TO_FREQ = {
        'C': 261.63, 'C#': 277.18, 'Db': 277.18,
        'D': 293.66, 'D#': 311.13, 'Eb': 311.13,
        'E': 329.63,
        'F': 349.23, 'F#': 369.99, 'Gb': 369.99,
        'G': 392.00, 'G#': 415.30, 'Ab': 415.30,
        'A': 440.00, 'A#': 466.16, 'Bb': 466.16,
        'B': 493.88,
    }

    freq = NOTE_TO_FREQ.get(pitch_class)
    if freq is None:
        return None

    # Octave adjustment
    octave = 4
    octave += octave_mod.count("'")
    octave -= octave_mod.count(',')

    # Duration: with L:1/8 default → multiplier 2 = 1 beat, 4 = 2 beats, 8 = 4 beats
    multiplier = int(duration_str) if duration_str else 1
    beats = multiplier / 2.0

    return {
        'notation': notation,
        'pitch_class': pitch_class,
        'octave': octave,
        'beats': beats,
        'freq': freq * (2 ** (octave - 4)),
        'multiplier': multiplier
    }


def beats_to_duration_description(beats: float) -> str:
    """Human-readable duration string."""
    if abs(beats - 4.0) < 0.01:
        return "whole note"
    elif abs(beats - 2.0) < 0.01:
        return "half note"
    elif abs(beats - 1.0) < 0.01:
        return "quarter note"
    elif abs(beats - 0.5) < 0.01:
        return "eighth note"
    else:
        return f"{beats:.1f} beats"