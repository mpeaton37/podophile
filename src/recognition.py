# src/recognition.py
# src/recognition.py
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from notes import NOTE_LIBRARY
from typing import Dict, Any, Tuple
from collections import Counter
import yaml


def load_config():
    config_path = os.environ.get("PODO_CONFIG")
    if not config_path or not os.path.exists(config_path):
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.yaml")
    if not os.path.exists(config_path):
        config_path = "config/config.yaml"
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


class Recognition:
    """
    Configurable note/hook recognizer.
    Supports different modes (currently 'voting').
    """
    def __init__(self, config=None):
        if config is None:
            config = load_config()
        
        rec_cfg = config.get("recognition", {})
        
        self.mode = rec_cfg.get("mode", "voting")
        self.history_length = rec_cfg.get("history_length", 12)
        self.min_confirm = rec_cfg.get("min_confirm", 5)
        self.low_note_min_confirm = rec_cfg.get("low_note_min_confirm", 6)
        self.min_score_threshold = rec_cfg.get("min_score_threshold", 0.48)
        self.debug = rec_cfg.get("debug", False)

        self.note_library = NOTE_LIBRARY

        self.hook_library = {
            'LowE_riff': ['E2'],
            'A_section': ['A2'],
            'G_riff':    ['G3', 'G2'],
            'HigherE':   ['E4', 'E5', 'E6'],
        }

        self.recent_notes = []

    def detect_note(self, features: Dict[str, Any]) -> Tuple[str, float]:
        """Return best individual note name + confidence."""
        pitch = features.get('pitch', 0.0)
        pitch_conf = features.get('pitch_confidence', 0.0)
        rms = features.get('rms', 0.0)
        onset = features.get('onset_strength', 0.0)

        if rms < 0.005 or pitch < 50.0 or pitch > 1400.0:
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

        if best_score < self.min_score_threshold:
            return "None", 0.0

        return best_note, best_score

    def recognize(self, features: Dict[str, Any]) -> Tuple[str, float]:
        """Main recognition entry point — dispatches by mode."""
        if self.mode == "voting":
            return self._recognize_voting(features)
        else:
            # Future modes can be added here
            self.logger.warning(f"Unknown recognition mode: {self.mode}")
            return "None", 0.0

    def _recognize_voting(self, features: Dict[str, Any]) -> Tuple[str, float]:
        note, note_conf = self.detect_note(features)

        if note == "None":
            return "None", 0.0

        self.recent_notes.append(note)
        if len(self.recent_notes) > self.history_length:
            self.recent_notes.pop(0)

        if len(self.recent_notes) < 4:
            return "None", 0.0

        count = Counter(self.recent_notes)
        most_common_note, votes = count.most_common(1)[0]

        # Pitch-range aware voting
        if most_common_note == 'E2':
            required_votes = self.low_note_min_confirm
        else:
            required_votes = self.min_confirm

        if votes >= required_votes:
            for hook, notes in self.hook_library.items():
                if most_common_note in notes:
                    return hook, note_conf

        return "None", 0.0