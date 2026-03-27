import numpy as np
from typing import Dict, Any

class Recognition:
    """
    More forgiving recognition with debug output to see why matching fails.
    """
    def __init__(self):
        self.frame_count = 0

        # Very forgiving hook library for testing
        self.hook_library = {
            'E2_hook':  {'pitch_center': 82.4, 'tolerance': 80.0},   # very wide for low E
            'A2_hook':  {'pitch_center': 110.0, 'tolerance': 80.0},
            'D3_hook':  {'pitch_center': 146.8, 'tolerance': 90.0},
            'G3_hook':  {'pitch_center': 196.0, 'tolerance': 100.0},
            'dummy_hook': {'pitch_center': 440.0, 'tolerance': 150.0},  # very wide fallback
        }

    def recognize(self, features: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        frame_id = features['frame_id']

        pitch = features.get('pitch', 0.0)
        pitch_conf = features.get('pitch_confidence', 0.0)
        onset = features.get('onset_strength', 0.0)

        # Base confidence
        base_conf = 0.5 * pitch_conf + 0.5 * onset

        if pitch > 70 and onset > 0.25:
            base_conf = min(0.96, base_conf + 0.38)

        variation = 0.05 * np.sin(self.frame_count * 0.1) + np.random.normal(0, 0.06)
        final_conf = float(np.clip(base_conf + variation, 0.35, 0.96))

        # Find best matching candidate with wide tolerance
        best_candidate = 'unknown'
        best_conf = final_conf * 0.4
        best_diff = 9999

        if pitch > 70:
            for name, info in self.hook_library.items():
                diff = abs(pitch - info['pitch_center'])
                if diff < best_diff:
                    best_diff = diff
                if diff < info['tolerance']:
                    match_score = 1.0 - (diff / info['tolerance'])
                    candidate_conf = final_conf * 0.5 + match_score * 0.5
                    if candidate_conf > best_conf:
                        best_conf = candidate_conf
                        best_candidate = name

        # Debug output every 8 frames to see what's happening
        if self.frame_count % 8 == 0:
            print(f"DEBUG [{frame_id}] pitch={pitch:.1f}Hz  onset={onset:.3f}  conf={final_conf:.3f}  → candidate={best_candidate} (diff={best_diff:.1f})")

        return {
            'frame_id': frame_id,
            'candidate': best_candidate,
            'confidence': final_conf,
            'rank': 1,
            'pitch': pitch,
            'pitch_confidence': pitch_conf
        }