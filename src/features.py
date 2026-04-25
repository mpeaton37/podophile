import numpy as np
import librosa
from typing import Dict, Any
import yaml
import os
from logger import setup_logger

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
        self.logger = setup_logger("features")
        if config is None:
            config = load_config()
        features_cfg = config.get("features", {})
        self.sample_rate = features_cfg.get("sample_rate", 44100)
        self.debug = features_cfg.get("debug", False)
        # Allow test config to override YIN params
        self.yin_fmin = features_cfg.get("yin_fmin", 65.0)
        self.yin_fmax = features_cfg.get("yin_fmax", 1200.0)
        self.yin_frame_length = features_cfg.get("yin_frame_length", 2048)
        self.yin_hop_length = features_cfg.get("yin_hop_length", 512)
        self.yin_trough_threshold = features_cfg.get("yin_trough_threshold", 0.08)
        self.frame_count = 0

    def process(self, audio_frame: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        frame_id = audio_frame.get('frame_id', self.frame_count)

        # === EARLY DEBUG - should always appear ===
        audio = np.array(audio_frame['audio'], dtype=np.float32)
       # print(f"PROCESS START | frame={self.frame_count} | audio_len={len(audio)} | rms_in_frame={audio_frame.get('rms',0):.4f}")

        if len(audio) < 512:
            print("WARNING: Audio too short")
            return {'pitch': 0.0, 'pitch_confidence': 0.0, 'rms': 0.0, 'onset_strength': 0.0, 'frame_id': frame_id}

        rms = float(np.sqrt(np.mean(audio ** 2)))
        onset_strength = float(np.mean(librosa.onset.onset_strength(y=audio, sr=self.sample_rate)))

        raw_pitch = 0.0
        pitch_confidence = 0.0

        try:
#            print(f"→ YIN called | audio_len={len(audio)} | rms={rms:.4f} | frame={self.frame_count}")

            f0 = librosa.yin(
                y=audio,
                fmin=self.yin_fmin,
                fmax=self.yin_fmax,
                sr=self.sample_rate,
                frame_length=self.yin_frame_length,
                hop_length=self.yin_hop_length,
                trough_threshold=self.yin_trough_threshold
            )

            valid_f0 = f0[(f0 > self.yin_fmin) & (f0 < self.yin_fmax)]
            
            # More lenient threshold
            if len(valid_f0) >= 2:        # changed from >3
                raw_pitch = float(np.median(valid_f0))
                consistency = 1.0 - np.std(valid_f0) / (np.mean(valid_f0) + 1e-6)
                energy_factor = min(rms * 12.0, 1.0)
                pitch_confidence = float(0.65 * consistency + 0.35 * energy_factor)
            else:
                raw_pitch = 0.0
                pitch_confidence = 0.0

            if self.frame_count % 6 == 0:
                self.logger.info(f"YIN | pitch={raw_pitch:6.1f} Hz | conf={pitch_confidence:.3f} | rms={rms:.4f}")

        except Exception as e:
            print(f"❌ YIN CRASH: {e}")
            raw_pitch = 0.0
            pitch_confidence = 0.0

        return {
            'pitch': float(raw_pitch),
            'pitch_confidence': float(pitch_confidence),
            'rms': float(rms),
            'onset_strength': float(onset_strength),
            'frame_id': frame_id
        }