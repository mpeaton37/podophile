import numpy as np
from typing import Dict, Any, Tuple
from collections import Counter

class Recognition:
    """
    Stateful hook recognizer with temporal stability.
    Added reset() so each test file starts clean.
    """
    def __init__(self):
        self.hook_library = {
            "LowE_riff": {"center": 82.4,  "tolerance": 5.0},
            "A_section": {"center": 110.0, "tolerance": 6.0},
            "G_riff":    {"center": 196.0, "tolerance": 7.0},
            "HigherE":   {"center": 329.6, "tolerance": 12.0},
        }

        self.recent_candidates = []
        self.history_length = 10
        self.min_confirm = 4

    def reset(self):
        """Clear history between files (essential for tests)"""
        self.recent_candidates = []

    def recognize(self, features: Dict[str, Any]) -> Tuple[str, float]:
        pitch = features.get('pitch', 0.0)
        pitch_conf = features.get('pitch_confidence', 0.0)
        onset = features.get('onset_strength', 0.0)
        rms = features.get('rms', 0.0)

        if rms < 0.022 or pitch < 65.0 or pitch > 480:
            candidate = "None"
            score = 0.0
        else:
            best_candidate = "None"
            best_score = 0.0

            for name, info in self.hook_library.items():
                diff = abs(pitch - info["center"])
                if diff <= info["tolerance"]:
                    pitch_score = 1.0 - (diff / info["tolerance"])
                    score = 0.75 * pitch_conf + 0.18 * pitch_score + 0.05 * onset + 0.02 * rms

                    if score > best_score:
                        best_score = score
                        best_candidate = name

            candidate = best_candidate if best_score >= 0.68 else "None"
            score = best_score if best_score >= 0.68 else 0.0

        # Update history
        self.recent_candidates.append(candidate)
        if len(self.recent_candidates) > self.history_length:
            self.recent_candidates.pop(0)

        # Temporal voting
        if len(self.recent_candidates) >= self.min_confirm:
            count = Counter(self.recent_candidates)
            most_common, votes = count.most_common(1)[0]
            if votes >= self.min_confirm:
                return most_common, score

        return "None", 0.0