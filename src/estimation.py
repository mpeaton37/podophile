import numpy as np
from typing import Dict, Any
import yaml
import os
from logger import setup_logger
import stateest


def load_config():
    config_path = os.environ.get("PODO_CONFIG")
    if not config_path or not os.path.exists(config_path):
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.yaml")
    if not os.path.exists(config_path):
        config_path = "config/config.yaml"
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


class Estimation:
    """
    Enhanced Estimation with separate Kalman filter for pitch tracking.
    Includes covariance reset on note changes for better Low E response.
    """
    def __init__(self, config=None):
        self.logger = setup_logger("estimation")
        if config is None:
            config = load_config()
        estimation_cfg = config.get("estimation", {})
        self.debug = estimation_cfg.get("debug", False)
        self.use_stateest = estimation_cfg.get("use_stateest", True)
        self.stateest_instance = None
        self.pitch_kalman = None
        self._fallback_mode = False

        self.frame_count = 0

        self.state = {
            'frame_count': 0,
            'phase_error': 0.0,
            'tempo': 120.0,
            'tempo_velocity': 0.0,
            'confidence': 0.0,
            'stability': 0.0,
            'covariance': 1.0,
            'rms': 0.0,
            'onset_strength': 0.0,
            'pitch': 0.0,           # smoothed pitch
            'raw_pitch': 0.0,
        }

        if self.use_stateest:
            self._init_kalman_filters()

    def _init_kalman_filters(self):
        try:
            # Confidence Kalman
            F = np.array([[1.0, 1.0], [0.0, 1.0]])
            Q = np.eye(2) * 0.012
            H = np.array([[1.0, 0.0]])
            R = np.array([[0.25]])
            self.stateest_instance = stateest.KalmanFilter(F, Q, H, R, np.zeros((2, 1)))
            self.stateest_instance.init(np.zeros(2), np.eye(2) * 10.0)

            # Pitch Kalman (separate)
            Fp = np.array([[1.0, 1.0], [0.0, 1.0]])
            Qp = np.eye(2) * 0.008
            Hp = np.array([[1.0, 0.0]])
            self.pitch_kalman = stateest.KalmanFilter(Fp, Qp, Hp, np.array([[0.6]]), np.zeros((2, 1)))
            self.pitch_kalman.init(np.zeros(2), np.eye(2) * 8.0)

            self.logger.info("✅ Kalman filters initialized (confidence + pitch)")

        except Exception as e:
            self.logger.warning(f"Kalman init failed: {e}")
            self._fallback_mode = True

    def update(self, features: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        self.state['frame_count'] = self.frame_count

        raw_pitch = features.get('pitch', 0.0)
        pitch_conf = features.get('pitch_confidence', 0.0)
        rms = features.get('rms', 0.0)
        onset = features.get('onset_strength', 0.0)

        self.state['raw_pitch'] = raw_pitch
        self.state['rms'] = rms
        self.state['onset_strength'] = onset

        # === Pitch Kalman with reset on note change ===
        if self.pitch_kalman is not None and raw_pitch > 40.0:
            current_pitch = self.state.get('pitch', 0.0)

            # Strong onset or big pitch jump → reset covariance (trust new measurement)
            if onset > 0.35 or abs(raw_pitch - current_pitch) > 12.0:
                self.pitch_kalman.init(np.array([raw_pitch, 0.0]), np.eye(2) * 12.0)

            z = np.array([raw_pitch])
            self.pitch_kalman.update(z)

            s, _ = self.pitch_kalman.get_prediction_and_variance()
            self.state['pitch'] = float(s[0])
        else:
            self.state['pitch'] = raw_pitch

        # === Existing confidence + stability logic ===
        if 'conf_history' not in self.state:
            self.state['conf_history'] = []
        self.state['conf_history'].append(pitch_conf)
        if len(self.state['conf_history']) > 20:
            self.state['conf_history'].pop(0)

        smoothed = sum(self.state['conf_history']) / len(self.state['conf_history'])
        self.state['confidence'] = 0.62 * self.state.get('confidence', 0.0) + 0.38 * smoothed

        if onset > 0.22:
            self.state['stability'] = min(1.0, self.state.get('stability', 0.0) + 0.24)
        else:
            self.state['stability'] = max(0.25, self.state.get('stability', 0.0) - 0.09)

        # Confidence Kalman (unchanged)
        if not self._fallback_mode and self.stateest_instance is not None:
            try:
                z = np.array([pitch_conf])
                self.stateest_instance.update(z)
                result = self.stateest_instance.get_prediction_and_variance()
                if isinstance(result, tuple) and len(result) == 2:
                    s, P = result
                    kalman_val = float(np.asarray(s).ravel()[0])
                    cov_val = float(np.asarray(P).ravel()[0])
                else:
                    kalman_val = float(np.asarray(result).ravel()[0])
                    cov_val = 1.0

                self.state['confidence'] = 0.68 * kalman_val + 0.32 * self.state.get('confidence', 0.0)
                self.state['covariance'] = cov_val
            except Exception as e:
                self.logger.warning(f"Confidence Kalman warning: {e}")

        if self.debug or self.frame_count % 20 == 0:
            self.logger.debug(f"Est | pitch={self.state['pitch']:.1f} conf={self.state['confidence']:.3f} stab={self.state['stability']:.3f}")

        return self.state