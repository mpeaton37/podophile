# src/recognition.py
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from notes import NOTE_LIBRARY, filename_to_expected_note_and_freq
from typing import Dict, Any, Tuple
from collections import Counter
from logger import setup_logger

class Recognition:
    """
    Two-layer recognizer:
      1. Individual note detection (uses notes.py)
      2. Higher-level hook/riff mapping
    """
    def __init__(self):
        self.logger = setup_logger("recognition")
        self.note_library = NOTE_LIBRARY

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
        """Return best individual note name + confidence."""
        pitch = features.get('pitch', 0.0)
        pitch_conf = features.get('pitch_confidence', 0.0)
        rms = features.get('rms', 0.0)
        onset = features.get('onset_strength', 0.0)

        if rms < 0.005 or pitch < 65.0 or pitch > 1400.0:
            self.logger.debug(f"Note detection skipped: rms={rms:.4f}, pitch={pitch:.1f}")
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

                if score > best_score:
                    best_score = score
                    best_note = name

        if best_score < 0.52:
            self.logger.debug(f"No strong note detected: best_score={best_score:.2f}")
            return "None", 0.0

        self.logger.debug(f"Detected note: {best_note} (score={best_score:.2f}, pitch={pitch:.1f})")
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
                    self.logger.info(f"Recognized hook: {hook} (note={most_common_note}, votes={votes})")
                    return hook, note_conf

        return "None", 0.0
