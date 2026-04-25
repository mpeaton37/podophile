import numpy as np
from typing import Dict, Any
import yaml
import os
import time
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
    3-State Lagged Pitch Kalman with timing diagnostics.
    """
    def __init__(self, config=None):
        self.logger = setup_logger("estimation")
        if config is None:
            config = load_config()
        estimation_cfg = config.get("estimation", {})

        self.use_stateest = estimation_cfg.get("use_stateest", True)
        self.pitch_kalman = None
        self.frame_count = 0
        self.kalman_time_total = 0.0
        self.kalman_calls = 0

        self.state = {
            'frame_count': 0,
            'pitch': 0.0,
            'raw_pitch': 0.0,
            'pitch_reliability': 0.0,
            'confidence': 0.0,
            'stability': 0.0,
            'rms': 0.0,
            'onset_strength': 0.0,
            'pitch_history': [0.0, 0.0, 0.0],
        }

        if self.use_stateest:
            self._init_3state_kalman()

    def _init_3state_kalman(self):
        try:
            F = np.eye(3)
            Q = np.diag([0.018, 0.006, 0.003])
            H = np.array([[1.0, 0.0, 0.0]])
            R = np.array([[0.6]])

            self.pitch_kalman = stateest.KalmanFilter(F, Q, H, R, np.zeros((3, 1)))
            self.pitch_kalman.init(np.zeros(3), np.eye(3) * 8.0)

            self.logger.info("✅ 3-State Lagged Pitch Kalman initialized")
        except Exception as e:
            self.logger.warning(f"3-State Kalman init failed: {e}")
            self.pitch_kalman = None

    def update(self, features: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        self.state['frame_count'] = self.frame_count

        raw_pitch = features.get('pitch', 0.0)
        y_in_conf = features.get('pitch_confidence', 0.0)
        rms = features.get('rms', 0.0)
        onset = features.get('onset_strength', 0.0)

        self.state['raw_pitch'] = raw_pitch
        self.state['rms'] = rms
        self.state['onset_strength'] = onset

        kalman_start = time.perf_counter()

        if self.pitch_kalman is not None and raw_pitch > 40.0:
            if onset > 0.28 or abs(raw_pitch - self.state.get('pitch', 0.0)) > 12.0:
                old1 = self.state.get('pitch', raw_pitch)
                old2 = self.state['pitch_history'][0]
                self.pitch_kalman.init(
                    np.array([raw_pitch, old1, old2]),
                    np.eye(3) * 14.0
                )

            conf_factor = max(0.15, y_in_conf)
            R_dynamic = np.array([[0.8 / (conf_factor ** 1.7)]])
            if raw_pitch < 130:
                R_dynamic *= 1.35

            self.pitch_kalman.setR(R_dynamic)
            self.pitch_kalman.update(np.array([raw_pitch]))

            s, P = self.pitch_kalman.get_prediction_and_variance()
            self.state['pitch'] = float(s[0])
            self.state['covariance'] = float(P[0,0])
            self.state['pitch_history'] = [self.state['pitch'], s[1], s[2]]

        else:
            self.state['pitch'] = raw_pitch
            self.state['covariance'] = 6.0

        kalman_time = time.perf_counter() - kalman_start
        self.kalman_time_total += kalman_time
        self.kalman_calls += 1

        # Occasional performance report (~every 2 seconds)
        if self.frame_count % 100 == 0:
            avg_time = self.kalman_time_total / self.kalman_calls
            self.logger.info(f"Kalman perf | avg={avg_time*1000:.2f} ms | last={kalman_time*1000:.2f} ms")

        # Reliability calculation (unchanged)
        cov = self.state['covariance']
        reliability = max(0.0, min(1.0, 1.22 - (cov / 6.8)))
        if raw_pitch < 130:
            reliability *= 0.84
        if onset > 0.32:
            reliability = min(1.0, reliability + 0.18)

        self.state['pitch_reliability'] = float(reliability)
        self.state['confidence'] = float(y_in_conf)

        if onset > 0.22:
            self.state['stability'] = min(1.0, self.state.get('stability', 0.0) + 0.28)
        else:
            self.state['stability'] = max(0.25, self.state.get('stability', 0.0) - 0.12)

        return self.state