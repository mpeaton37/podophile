import numpy as np
import librosa
from typing import Dict, Any
import yaml
import os

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

class FeatureExtractor:
    """
    Clean YIN-based extractor for guitar single notes.
    Processes the full clip for dataset files (sustained notes).
    """
    def __init__(self, config=None):
        if config is None:
            config = load_config()
        features_cfg = config.get("features", {})
        self.sample_rate = features_cfg.get("sample_rate", 44100)
        self.debug = features_cfg.get("debug", False)
        self.frame_count = 0

    def process(self, audio_frame: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        frame_id = audio_frame.get('frame_id', self.frame_count)

        # Full clip for dataset test files
        audio = np.array(audio_frame['audio'], dtype=np.float32)

        if len(audio) < 512:
            return {'pitch': 0.0, 'pitch_confidence': 0.0, 'rms': 0.0, 'onset_strength': 0.0, 'frame_id': frame_id}

        rms = float(np.sqrt(np.mean(audio ** 2)))
        onset_strength = float(np.mean(librosa.onset.onset_strength(y=audio, sr=self.sample_rate)))

        try:
            f0 = librosa.yin(
                y=audio,
                fmin=65.0,
                fmax=1200.0,
                sr=self.sample_rate,
                frame_length=2048,
                hop_length=512,
                trough_threshold=0.08
            )

            valid_f0 = f0[(f0 > 65) & (f0 < 1000)]
            raw_pitch = float(np.median(valid_f0)) if len(valid_f0) > 4 else 0.0

            # Simple confidence based on consistency and energy
            pitch_confidence = 0.0
            if len(valid_f0) > 5:
                consistency = 1.0 - np.std(valid_f0) / (np.mean(valid_f0) + 1e-6)
                energy_factor = min(rms * 12, 1.0)
                pitch_confidence = float(0.65 * consistency + 0.35 * energy_factor)

        except Exception:
            raw_pitch = 0.0
            pitch_confidence = 0.0

        if self.debug and self.frame_count % 10 == 0:
            print(f"DEBUG [{frame_id}] pitch={raw_pitch:.1f} Hz  rms={rms:.4f}  conf={pitch_confidence:.2f}")

        return {
            'pitch': float(raw_pitch),
            'pitch_confidence': float(pitch_confidence),
            'rms': float(rms),
            'onset_strength': float(onset_strength),
            'frame_id': frame_id
        }
