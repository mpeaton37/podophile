import numpy as np
from typing import Dict, Any, Tuple
from collections import Counter

class Recognition:
    """
    Improved hook recognizer - stronger LowE_riff detection
    """
    def __init__(self):
        self.hook_library = {
            "LowE_riff": {"center": 82.4,  "tolerance": 8.0},   # Wider for low E
            "A_section": {"center": 110.0, "tolerance": 7.0},
            "G_riff":    {"center": 196.0, "tolerance": 8.0},
            "HigherE":   {"center": 329.6, "tolerance": 12.0},
        }

        self.recent_candidates = []
        self.history_length = 10
        self.min_confirm = 4

    def recognize(self, features: Dict[str, Any]) -> Tuple[str, float]:
        pitch = features.get('pitch', 0.0)
        pitch_conf = features.get('pitch_confidence', 0.0)
        onset = features.get('onset_strength', 0.0)
        rms = features.get('rms', 0.0)

        if rms < 0.020 or pitch < 65.0 or pitch > 480:
            return "None", 0.0

        best_candidate = "None"
        best_score = 0.0

        for name, info in self.hook_library.items():
            center = info["center"]
            tol = info["tolerance"]
            diff = abs(pitch - center)
            if diff <= tol:
                pitch_score = 1.0 - (diff / tol)
                score = 0.78 * pitch_conf + 0.15 * pitch_score + 0.05 * onset + 0.02 * rms

                # Extra boost for LowE_riff when pitch is clearly low
                if name == "LowE_riff" and 75 < pitch < 90:
                    score *= 1.15

                if score > best_score:
                    best_score = score
                    best_candidate = name

        # Require reasonably strong match
        if best_score < 0.65:
            best_candidate = "None"
            best_score = 0.0

        # Temporal voting
        self.recent_candidates.append(best_candidate)
        if len(self.recent_candidates) > self.history_length:
            self.recent_candidates.pop(0)

        if len(self.recent_candidates) >= self.min_confirm:
            count = Counter(self.recent_candidates)
            most_common, votes = count.most_common(1)[0]
            if votes >= self.min_confirm and most_common != "None":
                return most_common, best_score

        return best_candidate, best_score