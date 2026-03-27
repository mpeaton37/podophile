import numpy as np
from typing import Dict, Any, Optional

import stateest


class Estimation:
    """
    Podophile Estimation Module - Ultra-safe version
    """

    def __init__(self, use_stateest: bool = True, fps: float = 100.0, simulate: bool = False):
        self.use_stateest = use_stateest
        self.stateest_instance = None
        self._fallback_mode = False
        self.fps = fps
        self.dt = 1.0 / fps
        self.simulate = simulate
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

            'beat_position': 0,
            'key_signature': 'C',
            'current_chord': None,
            'section': 'unknown',
        }

        if use_stateest:
            self._try_load_stateest()

    def _try_load_stateest(self):
        try:
            print("✅ Loading stateest KalmanFilter (safe 2-state model)...")

            F = np.array([[1.0, 1.0],
                          [0.0, 1.0]])

            Q = np.eye(2) * 0.012
            H = np.array([[1.0, 0.0]])
            R = np.array([[0.25]])
            B = np.zeros((2, 1))

            self.stateest_instance = stateest.KalmanFilter(F, Q, H, R, B)
            self.stateest_instance.init(np.zeros(2), np.eye(2) * 10.0)

            print("✅ KalmanFilter initialized successfully")
        except Exception as e:
            print(f"⚠️ KalmanFilter init failed: {e}")
            self._fallback_mode = True

    def _get_simulated_measurement(self) -> float:
        self.sim_frame += 1
        base = 0.68 + 0.20 * np.sin(self.sim_frame * 0.08)
        noise = np.random.normal(0, 0.085)
        return float(np.clip(base + noise, 0.40, 0.93))

    def update(self, recognition_result: Dict[str, Any], features: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self.frame_count += 1
        self.state['frame_count'] = self.frame_count

        if self.simulate:
            rec_conf = self._get_simulated_measurement()
        else:
            rec_conf = recognition_result.get('confidence', 0.0)

        onset = features.get('onset_strength', 0.0) if features else 0.0

        # Confidence smoothing
        if 'conf_history' not in self.state:
            self.state['conf_history'] = []
        self.state['conf_history'].append(rec_conf)
        if len(self.state['conf_history']) > 20:
            self.state['conf_history'].pop(0)

        smoothed = sum(self.state['conf_history']) / len(self.state['conf_history'])
        self.state['confidence'] = 0.62 * self.state.get('confidence', 0.0) + 0.38 * smoothed

        # Stability from onsets
        if onset > 0.22:
            self.state['stability'] = min(1.0, self.state.get('stability', 0.0) + 0.24)
        else:
            self.state['stability'] = max(0.25, self.state.get('stability', 0.0) - 0.09)

        # Kalman update - ultra-safe version
        if not self._fallback_mode and self.stateest_instance is not None:
            try:
                z = np.array([rec_conf])
                self.stateest_instance.update(z)

                result = self.stateest_instance.get_prediction_and_variance()

                # Ultra-safe extraction
                if isinstance(result, tuple) and len(result) == 2:
                    s, P = result
                    # Force conversion to Python scalar
                    kalman_val = float(s) if np.isscalar(s) else float(np.asarray(s).ravel()[0])
                    cov_val = float(P) if np.isscalar(P) else float(np.asarray(P).ravel()[0])
                else:
                    kalman_val = float(result) if np.isscalar(result) else float(np.asarray(result).ravel()[0])
                    cov_val = 1.0

                self.state['confidence'] = 0.68 * kalman_val + 0.32 * self.state.get('confidence', 0.0)
                self.state['covariance'] = cov_val

                # Simulate phase_error for visibility
                self.state['phase_error'] = 0.01 * np.sin(self.frame_count * 0.13)

            except Exception as e:
                print(f"Kalman update warning: {e}")
        self.state['rms']= features.get('rms', 0.0)
        self.state['onset_strength'] = features.get('onset_strength', 0.0) 
        return self.state