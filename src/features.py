import numpy as np
import librosa
from typing import Dict, Any
import yaml
import os
from logger import setup_logger


def load_config():
    config_path = os.environ.get("PODO_CONFIG")
    if not config_path or not os.path.exists(config_path):
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.yaml")
    if not os.path.exists(config_path):
        config_path = "config/config.yaml"
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


class FeatureExtractor:
    """
    Clean YIN pitch extractor for real-time guitar.
    Passes raw pitch + confidence to Estimation for Kalman smoothing.
    """
    def __init__(self, config=None):
        self.logger = setup_logger("features")
        if config is None:
            config = load_config()

        features_cfg = config.get("features", {})
        
        self.sample_rate = features_cfg.get("sample_rate", 48000)
        self.debug = features_cfg.get("debug", False)

        # YIN parameters tuned for live guitar
        self.yin_fmin = features_cfg.get("yin_fmin", 48.0)
        self.yin_fmax = features_cfg.get("yin_fmax", 3200.0)
        self.yin_frame_length = features_cfg.get("yin_frame_length", 1024)
        self.yin_hop_length = features_cfg.get("yin_hop_length", 256)
        self.yin_trough_threshold = features_cfg.get("yin_trough_threshold", 0.018)

        self.frame_count = 0

    def process(self, audio_frame: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        frame_id = audio_frame.get('frame_id', self.frame_count)

        audio = np.array(audio_frame['audio'], dtype=np.float32)

        if len(audio) < 512:
            return {'pitch': 0.0, 'pitch_confidence': 0.0, 'rms': 0.0, 'onset_strength': 0.0, 'frame_id': frame_id}

        rms = float(np.sqrt(np.mean(audio ** 2)))
        onset_strength = float(np.mean(librosa.onset.onset_strength(y=audio, sr=self.sample_rate)))

        raw_pitch = 0.0
        pitch_confidence = 0.0

        try:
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

            if len(valid_f0) >= 2:
                raw_pitch = float(np.median(valid_f0))
                consistency = 1.0 - np.std(valid_f0) / (np.mean(valid_f0) + 1e-6)
                energy_factor = min(rms * 12.0, 1.0)
                pitch_confidence = float(0.65 * consistency + 0.35 * energy_factor)

            if self.debug and self.frame_count % 8 == 0:
                self.logger.info(
                    f"YIN | raw={raw_pitch:6.1f} Hz | conf={pitch_confidence:.3f} | rms={rms:.4f}"
                )

        except Exception as e:
            self.logger.error(f"YIN error: {e}")

        return {
            'pitch': float(raw_pitch),           # raw pitch → Estimation will smooth it
            'pitch_confidence': float(pitch_confidence),
            'rms': float(rms),
            'onset_strength': float(onset_strength),
            'frame_id': frame_id
        }