import numpy as np
from typing import Dict, Any
import time
from logger import setup_logger
import stateest


def load_config():
    """Robust config loader."""
    import yaml
    import os
    config_path = os.environ.get("PODO_CONFIG")
    if not config_path or not os.path.exists(config_path):
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.yaml")
    if not os.path.exists(config_path):
        config_path = "config/config.yaml"
    
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


class Estimation:
    """
    3-State Lagged Pitch Kalman + Phase 2.1:
    Note Duration Gating, Rolling History Management, and Full Modal Analyzer (7 modes).
    """

    def __init__(self, config=None):
        self.logger = setup_logger("estimation")
        if config is None:
            config = load_config()
        estimation_cfg = config.get("estimation", {})

        # === Existing core ===
        self.use_stateest = estimation_cfg.get("use_stateest", True)
        self.pitch_kalman = None
        self.frame_count = 0
        self.kalman_time_total = 0.0
        self.kalman_calls = 0

        # === Phase 2.1 Configuration ===
        self.min_note_beats = estimation_cfg.get("min_note_beats", 0.25)
        self.note_history_length = estimation_cfg.get("note_history_length", 16)
        self.mode_smoothing = estimation_cfg.get("mode_smoothing", 0.85)
        self.history_decay = estimation_cfg.get("history_decay", 0.92)
        self.enable_music_tracking = estimation_cfg.get("enable_music_tracking", True)
        self.default_tempo = estimation_cfg.get("default_tempo", 120.0)
        self.debug_logging = estimation_cfg.get("debug_logging", False)

        # === Core State (built dynamically for flexibility) ===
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
            # Phase 2.1 additions
            'chord': 'N.C.',
            'chord_quality': None,
            'chord_confidence': 0.0,
            'mode': 'Ionian',
            'mode_probs': [1/7]*7,
            'next_chord_probs': {},
        }

        # === Phase 2.1 History & Tracking ===
        self.note_history = []                    # list of dicts
        self.mode_probs = np.full(7, 1.0 / 7)
        self.modes = ["Ionian", "Dorian", "Phrygian", "Lydian",
                     "Mixolydian", "Aeolian", "Locrian"]
        self.key_history = []                     # (tonic_pc, mode_idx)

        self.last_note_change_time = time.time()
        self.last_pitch = 0.0
        self.current_tempo = self.default_tempo
        self._last_frame_time = time.time()

        # For logging state
        self._last_mode_idx = 0
        self._last_mode_probs = self.mode_probs.copy()
        self._last_chord = None
        self._last_chord_conf = 0.0

        if self.use_stateest:
            self._init_3state_kalman()

        self.logger.info("✅ Estimation initialized with Phase 2.1 (History + Modal)")

    def _init_3state_kalman(self):
        """Original 3-state lagged Kalman - unchanged."""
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

        # === Existing 3-State Pitch Kalman (unchanged) ===
                # === Kalman Filter Update - Clean & Reliable ===
        kalman_start = time.perf_counter()

        filtered_pitch = raw_pitch  # default fallback

        if self.pitch_kalman is not None and raw_pitch > 40.0:
            
            # Strong onset or big pitch jump → reset filter (new note)
            if (onset > 0.28 or 
                abs(raw_pitch - self.state.get('pitch', 0.0)) > 18.0):
                
                prev_pitch = self.state.get('pitch', raw_pitch)
                prev2 = self.state['pitch_history'][0] if self.state.get('pitch_history') else prev_pitch
                
                self.pitch_kalman.init(
                    np.array([raw_pitch, prev_pitch, prev2]), 
                    np.eye(3) * 12.0
                )

            # Confidence-gated update
            if y_in_conf > 0.32:                    # tunable threshold
                self.pitch_kalman.update(np.array([raw_pitch]))
                s, P = self.pitch_kalman.get_prediction_and_variance()
                
                filtered_pitch = float(s[0])
                self.state['covariance'] = float(P[0, 0])
                self.state['pitch_history'] = [filtered_pitch, float(s[1]), float(s[2])]
            else:
                # Low confidence: still use previous filtered state if available
                filtered_pitch = self.state.get('pitch', raw_pitch)
                self.state['covariance'] = 8.0

        # Always publish the best available pitch estimate
        self.state['pitch'] = filtered_pitch
        self.state['raw_pitch'] = raw_pitch

        # Kalman performance logging
        kalman_time = time.perf_counter() - kalman_start
        self.kalman_time_total += kalman_time
        self.kalman_calls += 1

        if self.frame_count % 100 == 0 and self.kalman_calls > 0:
            avg_time = self.kalman_time_total / self.kalman_calls
            self.logger.info(f"Kalman perf | avg={avg_time*1000:.2f} ms | last={kalman_time*1000:.2f} ms")

        # === Phase 2.1: History + Modal Layer ===
        if self.enable_music_tracking:
            self._update_note_history(features)
            mode_probs = self._update_mode_from_notes()
            chord_obs = self._estimate_chord_from_history(features)

            # Update main state (backward compatible)
            self.state['chord'] = chord_obs['chord']
            self.state['chord_quality'] = chord_obs.get('quality')
            self.state['chord_confidence'] = chord_obs['confidence']
            self.state['mode'] = self.modes[np.argmax(mode_probs)]
            self.state['mode_probs'] = mode_probs.tolist()
            self.state['next_chord_probs'] = {}  # Phase 2.2 placeholder

            # === Debug/Info Logging for Phase 2.1 ===
            if self.debug_logging:
                self._log_note_history_debug(features)
                self._log_mode_debug(mode_probs)
                self._log_chord_debug(chord_obs)
                self._log_key_history_debug()

        # Reliability & stability (unchanged)
        cov = self.state.get('covariance', 6.0)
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

    # ==================== Phase 2.1 Helpers ====================

    def _update_note_history(self, features: Dict[str, Any]):
        """Detect note changes, apply duration gating, maintain weighted history."""
        pitch = self.state.get('pitch', 0.0)
        confidence = features.get('pitch_confidence', 0.5)
        timestamp = time.time()
        onset = features.get('onset_strength', 0.0)

        seconds_per_beat = 60.0 / self.current_tempo if self.current_tempo > 0 else 0.5

        pitch_jump = abs(pitch - self.last_pitch)
        note_changed = (pitch_jump > 8.0) or (onset > 0.22)

        accepted = False
        duration_beats = 0.0

        if note_changed and self.last_pitch > 40:
            duration_sec = timestamp - self.last_note_change_time
            duration_beats = duration_sec / seconds_per_beat

            if duration_beats >= self.min_note_beats:
                entry = {
                    'pitch': self.last_pitch,
                    'duration_beats': duration_beats,
                    'confidence': confidence,
                    'timestamp': self.last_note_change_time,
                    'weight': duration_beats * confidence
                }
                self.note_history.append(entry)
                accepted = True

                if len(self.note_history) > self.note_history_length:
                    self.note_history = self.note_history[-self.note_history_length:]

        # Logging for note change detection and history
        if self.debug_logging:
            if note_changed:
                msg = (
                    f"Note change detected: pitch={self.last_pitch:.2f}Hz, "
                    f"jump={pitch_jump:.2f}Hz, duration_beats={duration_beats:.2f}, "
                    f"accepted={'yes' if accepted else 'no'}"
                )
                self.logger.debug(msg)
            if accepted:
                entry = self.note_history[-1]
                self.logger.debug(
                    f"Added note to history: pitch={entry['pitch']:.2f}Hz, "
                    f"duration={entry['duration_beats']:.2f}b, "
                    f"weight={entry['weight']:.2f}, conf={entry['confidence']:.2f}"
                )

        self.last_note_change_time = timestamp
        self.last_pitch = pitch

        # Exponential decay of older entries
        for entry in self.note_history:
            entry['weight'] *= self.history_decay

    def _update_mode_from_notes(self) -> np.ndarray:
        """7-mode analyzer from weighted note history."""
        if not self.note_history:
            return self.mode_probs

        pc_hist = np.zeros(12)
        for entry in self.note_history:
            midi = int(round(self._freq_to_midi(entry['pitch'])))
            pc = midi % 12
            pc_hist[pc] += entry['weight']

        tonic_pc = int(np.argmax(pc_hist))

        mode_templates = [
            [0, 2, 4, 5, 7, 9, 11],  # Ionian
            [0, 2, 3, 5, 7, 9, 10],  # Dorian
            [0, 1, 3, 5, 7, 8, 10],  # Phrygian
            [0, 2, 4, 6, 7, 9, 11],  # Lydian
            [0, 2, 4, 5, 7, 9, 10],  # Mixolydian
            [0, 2, 3, 5, 7, 8, 10],  # Aeolian
            [0, 1, 3, 5, 6, 8, 10],  # Locrian
        ]

        mode_scores = np.array([
            sum(pc_hist[(tonic_pc + deg) % 12] for deg in degrees)
            for degrees in mode_templates
        ])

        if np.sum(mode_scores) > 0:
            mode_probs = mode_scores / np.sum(mode_scores)
        else:
            mode_probs = np.full(7, 1.0 / 7)

        # Exponential smoothing
        self.mode_probs = (self.mode_smoothing * self.mode_probs +
                          (1 - self.mode_smoothing) * mode_probs)
        self.mode_probs /= np.sum(self.mode_probs)

        # Update key history
        best_mode_idx = int(np.argmax(self.mode_probs))
        self.key_history.append((tonic_pc, best_mode_idx))
        if len(self.key_history) > self.note_history_length:
            self.key_history = self.key_history[-self.note_history_length:]

        return self.mode_probs

    def _estimate_chord_from_history(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Simple chord estimator from history + current mode."""
        if not self.note_history:
            return {'chord': 'N.C.', 'quality': None, 'confidence': 0.0, 'roman_idx': -1}

        pc_hist = np.zeros(12)
        for entry in self.note_history:
            midi = int(round(self._freq_to_midi(entry['pitch'])))
            pc = midi % 12
            pc_hist[pc] += entry['weight']

        root_pc = int(np.argmax(pc_hist))
        note_names = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
        chord_name = note_names[root_pc]

        # Diatonic check
        mode_idx = int(np.argmax(self.mode_probs))
        mode_templates = [  # same as above
            [0,2,4,5,7,9,11], [0,2,3,5,7,9,10], [0,1,3,5,7,8,10],
            [0,2,4,6,7,9,11], [0,2,4,5,7,9,10], [0,2,3,5,7,8,10],
            [0,1,3,5,6,8,10]
        ]
        tonic_pc = self.key_history[-1][0] if self.key_history else root_pc
        scale = [(tonic_pc + d) % 12 for d in mode_templates[mode_idx]]
        diatonic = root_pc in scale

        confidence = float(pc_hist[root_pc]) / (np.sum(pc_hist) + 1e-6)

        return {
            'chord': chord_name,
            'quality': "major" if diatonic else "other",   # improve in Phase 2.2
            'confidence': confidence,
            'roman_idx': scale.index(root_pc) if root_pc in scale else -1
        }

    # ==================== Logging Helpers ====================

    def _log_note_history_debug(self, features: Dict[str, Any]):
        # Already handled in _update_note_history for per-note events
        pass

    def _log_mode_debug(self, mode_probs):
        # Log every 8 frames or on mode change
        mode_idx = int(np.argmax(mode_probs))
        top2 = np.argsort(mode_probs)[::-1][:2]
        changed = (mode_idx != self._last_mode_idx) or (not np.allclose(mode_probs, self._last_mode_probs, atol=0.05))
        if self.frame_count % 8 == 0 or changed:
            msg = (
                f"Mode detection: {self.modes[top2[0]]} ({mode_probs[top2[0]]:.2f}), "
                f"{self.modes[top2[1]]} ({mode_probs[top2[1]]:.2f})"
            )
            if changed:
                self.logger.info(msg)
            else:
                self.logger.debug(msg)
            self._last_mode_idx = mode_idx
            self._last_mode_probs = mode_probs.copy()

    def _log_chord_debug(self, chord_obs):
        # Log only if confidence > 0.3 or chord changed
        chord = chord_obs['chord']
        quality = chord_obs.get('quality')
        conf = chord_obs.get('confidence', 0.0)
        changed = (chord != self._last_chord) or (abs(conf - self._last_chord_conf) > 0.15)
        if conf > 0.3 or changed:
            msg = f"Chord estimation: {chord} ({quality}), conf={conf:.2f}"
            if changed:
                self.logger.info(msg)
            else:
                self.logger.debug(msg)
            self._last_chord = chord
            self._last_chord_conf = conf

    def _log_key_history_debug(self):
        # Occasionally print a summary of key history
        if self.frame_count % 24 == 0 and self.key_history:
            tonic_pc, mode_idx = self.key_history[-1]
            note_names = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
            msg = f"Key history: tonic={note_names[tonic_pc]}, mode={self.modes[mode_idx]}"
            self.logger.debug(msg)

    @staticmethod
    def _freq_to_midi(freq: float) -> float:
        """Convert frequency (Hz) to MIDI note number."""
        if freq <= 0:
            return 0.0
        return 69 + 12 * np.log2(freq / 440.0)

    # === TODO: Phase 2.2 ===
    # - Integrate Kalman for mode/chord
    # - Markov/transition prediction for next_chord_probs
    # - Real-time tempo estimation

