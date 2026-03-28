import numpy as np
from typing import Dict, Any, Tuple
from collections import Counter

class Recognition:
    """
    Two-layer recognizer:
      1. Comprehensive individual note detection (E2 to E6)
      2. Higher-level hook/riff mapping
    """
    def __init__(self):
        # Layer 1: Full guitar note detection
        self.note_library = {
            'E2':  {'center': 82.41, 'tolerance': 6.0},
            'F2':  {'center': 87.31, 'tolerance': 6.0},
            'F#2': {'center': 92.50, 'tolerance': 6.0},
            'G2':  {'center': 98.00, 'tolerance': 6.5},
            'G#2': {'center': 103.83, 'tolerance': 6.5},
            'A2':  {'center': 110.00, 'tolerance': 7.0},
            'A#2': {'center': 116.54, 'tolerance': 7.0},
            'B2':  {'center': 123.47, 'tolerance': 7.0},
            'C3':  {'center': 130.81, 'tolerance': 7.5},
            'C#3': {'center': 138.59, 'tolerance': 7.5},
            'D3':  {'center': 146.83, 'tolerance': 8.0},
            'D#3': {'center': 155.56, 'tolerance': 8.0},
            'E3':  {'center': 164.81, 'tolerance': 8.5},
            'F3':  {'center': 174.61, 'tolerance': 8.5},
            'F#3': {'center': 185.00, 'tolerance': 9.0},
            'G3':  {'center': 196.00, 'tolerance': 9.0},
            'G#3': {'center': 207.65, 'tolerance': 9.5},
            'A3':  {'center': 220.00, 'tolerance': 9.5},
            'A#3': {'center': 233.08, 'tolerance': 10.0},
            'B3':  {'center': 246.94, 'tolerance': 10.0},
            'C4':  {'center': 261.63, 'tolerance': 10.5},
            'C#4': {'center': 277.18, 'tolerance': 11.0},
            'D4':  {'center': 293.66, 'tolerance': 11.0},
            'D#4': {'center': 311.13, 'tolerance': 11.5},
            'E4':  {'center': 329.63, 'tolerance': 12.0},
            'F4':  {'center': 349.23, 'tolerance': 12.0},
            'F#4': {'center': 369.99, 'tolerance': 13.0},
            'G4':  {'center': 392.00, 'tolerance': 13.0},
            'G#4': {'center': 415.30, 'tolerance': 14.0},
            'A4':  {'center': 440.00, 'tolerance': 14.0},
            'A#4': {'center': 466.16, 'tolerance': 15.0},
            'B4':  {'center': 493.88, 'tolerance': 15.0},
            'C5':  {'center': 523.25, 'tolerance': 16.0},
            'C#5': {'center': 554.37, 'tolerance': 16.0},
            'D5':  {'center': 587.33, 'tolerance': 17.0},
            'D#5': {'center': 622.25, 'tolerance': 17.0},
            'E5':  {'center': 659.25, 'tolerance': 18.0},
            'F5':  {'center': 698.46, 'tolerance': 18.0},
            'F#5': {'center': 739.99, 'tolerance': 19.0},
            'G5':  {'center': 783.99, 'tolerance': 19.0},
            'G#5': {'center': 830.61, 'tolerance': 20.0},
            'A5':  {'center': 880.00, 'tolerance': 20.0},
            'A#5': {'center': 932.33, 'tolerance': 21.0},
            'B5':  {'center': 987.77, 'tolerance': 21.0},
            'C6':  {'center': 1046.50, 'tolerance': 22.0},
            'C#6': {'center': 1108.73, 'tolerance': 22.0},
            'D6':  {'center': 1174.66, 'tolerance': 23.0},
            'D#6': {'center': 1244.51, 'tolerance': 23.0},
            'E6':  {'center': 1318.51, 'tolerance': 24.0},
        }

        # Layer 2: Hook mapping
        self.hook_library = {
            'LowE_riff': ['E2'],
            'A_section': ['A2'],
            'G_riff':    ['G3', 'G2'],
            'HigherE':   ['E4', 'E5', 'E6'],
        }

        self.recent_notes = []
        self.history_length = 12
        self.min_confirm = 5

    def reset(self):
        self.recent_notes.clear()

    def detect_note(self, features: Dict[str, Any]) -> Tuple[str, float]:
        """Return best individual note name + confidence with strong anti-octave bias."""
        pitch = features.get('pitch', 0.0)
        pitch_conf = features.get('pitch_confidence', 0.0)
        rms = features.get('rms', 0.0)
        onset = features.get('onset_strength', 0.0)

        if rms < 0.005 or pitch < 65.0 or pitch > 1400.0:
            return "None", 0.0

        best_note = "None"
        best_score = 0.0

        for name, info in self.note_library.items():
            center = info['center']
            tol = info['tolerance']
            diff = abs(pitch - center)

            if diff <= tol:
                pitch_score = max(0.0, 1.0 - (diff / tol))
                score = (0.68 * pitch_conf +
                         0.22 * pitch_score +
                         0.07 * onset +
                         0.03 * min(rms * 12, 1.0))

                # Strong anti-octave bias - this is the key for guitar
                if pitch < 320:
                    if name in ('E2', 'F2', 'G2', 'A2', 'B2', 'C3', 'D3'):
                        score *= 1.40   # Very strong boost for low fundamentals
                    elif name in ('E3', 'F3', 'G3', 'A3'):
                        score *= 1.20

                if score > best_score:
                    best_score = score
                    best_note = name

        # If the best candidate is still weak, try a simple harmonic check
        if best_score < 0.60 and pitch > 130:
            # Check if pitch looks like 2nd harmonic of a lower note
            candidate_fund = pitch / 2
            for name, info in self.note_library.items():
                center = info['center']
                if abs(candidate_fund - center) < info['tolerance'] * 1.2:
                    # Re-score with fundamental
                    score = 0.55 * pitch_conf   # lower confidence for harmonic correction
                    if score > best_score:
                        best_score = score
                        best_note = name
                    break

        if best_score < 0.50:
            return "None", 0.0

        return best_note, best_score

    def recognize(self, features: Dict[str, Any]) -> Tuple[str, float]:
        """Return hook name for backing triggers."""
        note, note_conf = self.detect_note(features)

        if note == "None":
            return "None", 0.0

        self.recent_notes.append(note)
        if len(self.recent_notes) > self.history_length:
            self.recent_notes.pop(0)

        if len(self.recent_notes) < self.min_confirm:
            return "None", 0.0

        count = Counter(self.recent_notes)
        most_common_note, votes = count.most_common(1)[0]

        if votes >= self.min_confirm:
            for hook, notes in self.hook_library.items():
                if most_common_note in notes:
                    return hook, note_conf

        return "None", 0.0