import numpy as np
import librosa
from typing import Dict, Any

class FeatureExtractor:
    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate
        self.frame_count = 0

    def process(self, audio_frame: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        audio = np.array(audio_frame['audio'], dtype=np.float32)

        rms = float(np.sqrt(np.mean(audio ** 2)))
        peak = float(np.max(np.abs(audio)))

        # Lightweight onset
        try:
            onset_env = librosa.onset.onset_strength(y=audio, sr=self.sample_rate)
            onset_strength = float(np.mean(onset_env)) if len(onset_env) > 0 else 0.0
        except:
            onset_strength = min(1.0, rms * 10.0)

        # Lightweight pitch (YIN with smaller window)
        try:
            f0 = librosa.yin(audio, fmin=80, fmax=1000, sr=self.sample_rate, frame_length=256)
            pitch = float(np.median(f0[f0 > 0])) if np.any(f0 > 0) else 0.0
            pitch_confidence = 0.7 if pitch > 0 else 0.0
        except:
            pitch = 0.0
            pitch_confidence = 0.0

        return {
            'frame_id': audio_frame['frame_id'],
            'pitch': pitch,
            'pitch_confidence': pitch_confidence,
            'onset_strength': onset_strength,
            'rms': rms,
            'peak': peak,
            'chroma': [0.1] * 12,
        }