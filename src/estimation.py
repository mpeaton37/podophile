import numpy as np
from typing import Dict, Any
import yaml
import os
from logger import setup_logger

import stateest

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

class Estimation:
    """
    Podophile Estimation Module - Clean signature, always returns dict
    """

    def __init__(self, config=None):
        self.logger = setup_logger("estimation")
        if config is None:
            config = load_config()
        estimation_cfg = config.get("estimation", {})
        self.use_stateest = estimation_cfg.get("use_stateest", True)
        self.stateest_instance = None
        self._fallback_mode = False
        self.fps = estimation_cfg.get("fps", 100.0)
        self.dt = 1.0 / self.fps
        self.simulate = estimation_cfg.get("simulate", False)
        self.sim_frame = 0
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
        }

        if self.use_stateest:
            self._try_load_stateest()

    def _try_load_stateest(self):
        try:
            self.logger.info("Loading stateest KalmanFilter (safe 2-state model)...")

            F = np.array([[1.0, 1.0], [0.0, 1.0]])
            Q = np.eye(2) * 0.012
            H = np.array([[1.0, 0.0]])
            R = np.array([[0.25]])
            B = np.zeros((2, 1))

            self.stateest_instance = stateest.KalmanFilter(F, Q, H, R, B)
            self.stateest_instance.init(np.zeros(2), np.eye(2) * 10.0)
            self.logger.info("KalmanFilter initialized successfully")
        except Exception as e:
            self.logger.warning(f"KalmanFilter init failed: {e}")
            self._fallback_mode = True

    def update(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Update with features only. Always returns a dict."""
        self.frame_count += 1
        self.state['frame_count'] = self.frame_count

        rms = features.get('rms', 0.0)
        pitch_conf = features.get('pitch_confidence', 0.0)
        onset = features.get('onset_strength', 0.0)

        # Confidence smoothing
        if 'conf_history' not in self.state:
            self.state['conf_history'] = []
        self.state['conf_history'].append(pitch_conf)
        if len(self.state['conf_history']) > 20:
            self.state['conf_history'].pop(0)

        smoothed = sum(self.state['conf_history']) / len(self.state['conf_history'])
        self.state['confidence'] = 0.62 * self.state.get('confidence', 0.0) + 0.38 * smoothed

        # Stability from onsets
        if onset > 0.22:
            self.state['stability'] = min(1.0, self.state.get('stability', 0.0) + 0.24)
        else:
            self.state['stability'] = max(0.25, self.state.get('stability', 0.0) - 0.09)

        self.state['rms'] = rms
        self.state['onset_strength'] = onset
        self.state['pitch'] = features.get('pitch', 0.0)

        # Kalman update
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
                self.state['phase_error'] = 0.01 * np.sin(self.frame_count * 0.13)

            except Exception as e:
                self.logger.warning(f"Kalman update warning: {e}")

        self.logger.debug(f"Estimation state: frame={self.frame_count}, conf={self.state['confidence']:.3f}, stab={self.state['stability']:.3f}, rms={rms:.4f}")

        return self.state
