import numpy as np

class FeatureExtractor:
    def __init__(self):
        self.frame_count = 0
        self.base_tempo = 120.0

    def process(self, audio_frame: dict) -> dict:
        self.frame_count += 1
        frame_id = audio_frame['frame_id']

        # Simulate musical playing with some natural variation
        # Strong onsets on every 4th frame (quarter notes)
        onset_strength = 0.85 if frame_id % 4 == 0 else 0.15 + 0.1 * np.random.rand()

        # Pitch wanders around a tonal center
        pitch = 440.0 + 80.0 * np.sin(frame_id * 0.08) + np.random.normal(0, 8.0)

        # Pitch confidence drops during fast playing or distortion
        pitch_confidence = 0.9 if onset_strength > 0.5 else 0.55

        return {
            'frame_id': frame_id,
            'pitch': float(pitch),
            'pitch_confidence': float(pitch_confidence),
            'onset_strength': float(onset_strength),
            'chroma': [0.1] * 12,          # placeholder for later
            'rms': 0.4 + 0.3 * np.random.rand()
        }