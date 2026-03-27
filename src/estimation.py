import sys
import numpy as np
from typing import Dict, Any, Optional

# Path to your compiled bindings
STATEEST_PATH = "/home/mpeaton/projects/STATE/state-est-testbed/python/stateest"
if STATEEST_PATH not in sys.path:
    sys.path.insert(0, STATEEST_PATH)

import _stateest

class Estimation:
    def __init__(self, use_stateest: bool = True):
        self.use_stateest = use_stateest
        self.stateest = None
        self._fallback_mode = False

        self.state = {
            'position': 0,
            'confidence': 0.0,
            'tempo': 120.0,
            'key': 'C',
            'stability': 0.0,
            'phase': 0.0,
            'covariance': 1.0
        }
        self.confidence_history: list[float] = []

        if use_stateest:
            self._try_load_stateest()

    def _try_load_stateest(self):
        try:
            print("✅ KalmanFilter loaded from C++ bindings")

            # 2-state model: position (beat phase) + velocity (tempo drift)
            F = np.array([[1.0, 1.0], [0.0, 1.0]])   # constant velocity model
            Q = np.eye(2) * 0.005                     # process noise
            H = np.array([[1.0, 0.0]])                # observe position
            R = np.array([[0.3]])                     # measurement noise - tune this
            B = np.zeros((2, 1))

            self.stateest = _stateest.KalmanFilter(F, Q, H, R, B)
            self.stateest.init(np.zeros(2), np.eye(2) * 5.0)

            print("✅ KalmanFilter initialized with musical model")
        except Exception as e:
            print(f"⚠️ Kalman init failed: {e}")
            self._fallback_mode = True

    def update(self, recognition_result: Dict[str, Any], features: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self.state['position'] += 1

        rec_conf = recognition_result.get('confidence', 0.0)

        # Confidence smoothing
        self.confidence_history.append(rec_conf)
        if len(self.confidence_history) > 15:
            self.confidence_history.pop(0)
        smoothed = sum(self.confidence_history) / len(self.confidence_history)

        self.state['confidence'] = 0.6 * self.state['confidence'] + 0.4 * smoothed

        if features:
            onset = features.get('onset_strength', 0.0)
            self.state['stability'] = min(1.0, self.state.get('stability', 0.0) + (0.25 if onset > 0.2 else -0.08))

        # Use Kalman Filter
        if not self._fallback_mode and self.stateest is not None:
            try:
                z = np.array([rec_conf])                    # measurement = confidence
                self.stateest.update(z)

                s, P = self.stateest.get_prediction_and_variance()

                kalman_conf = float(s)
                self.state['confidence'] = 0.65 * kalman_conf + 0.35 * self.state['confidence']
                self.state['covariance'] = float(P)
                self.state['stability'] = max(0.2, 1.0 - float(P))

            except Exception as e:
                print(f"Kalman update warning: {e}")

        return self.state