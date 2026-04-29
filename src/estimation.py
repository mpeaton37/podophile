import numpy as np
from typing import Dict, Any
import time
from logger import setup_logger
import stateest
from collections import deque


class Note:
    """Represents a detected musical note with metadata."""
    def __init__(self, pitch: float, start_time: float, confidence: float = 0.0):
        self.pitch = pitch
        self.start_time = start_time
        self.duration_beats = 0.0
        self.confidence = confidence
        self.weight = 0.0
        self.is_on = True                     # True while the note is actively sounding

    def finalize(self, duration_beats: float):
        self.duration_beats = duration_beats
        self.weight = duration_beats * self.confidence
        self.is_on = False                    # Note has ended

    def is_valid(self) -> bool:
        """Return True if this note is musically meaningful."""
        if self.pitch < 60.0:
            return False
        if self.confidence < 0.35:
            return False
        if 0 < self.duration_beats < 0.1:
            return False
        return True

    def __repr__(self):
        note_name = Estimation._freq_to_note_name(self.pitch) if hasattr(Estimation, '_freq_to_note_name') else "???"
        status = "ON" if self.is_on else "OFF"
        return f"Note({status} {note_name}, pitch={self.pitch:.1f}Hz, dur={self.duration_beats:.2f}b, conf={self.confidence:.2f})"


class Estimation:
    """
    3-State Lagged Pitch Kalman + Phase 2.1 Musical Intelligence.
    """
    def __init__(self, config=None):
        if config is None:
            config = load_config()
        estimation_cfg = config.get("estimation", {})

        self.logger = setup_logger("estimation", "DEBUG" if estimation_cfg.get("debug_logging", False) else "INFO")

        # Core Kalman
        self.use_stateest = estimation_cfg.get("use_stateest", True)
        self.pitch_kalman = None
        self.frame_count = 0
        self.kalman_time_total = 0.0
        self.kalman_calls = 0

        # Configuration
        self.min_note_beats = estimation_cfg.get("min_note_beats", 0.25)
        self.note_history_length = estimation_cfg.get("note_history_length", 16)
        self.mode_smoothing = estimation_cfg.get("mode_smoothing", 0.85)
        self.enable_music_tracking = estimation_cfg.get("enable_music_tracking", True)
        self.default_tempo = estimation_cfg.get("default_tempo", 120.0)
        self.debug_logging = estimation_cfg.get("debug_logging", False)

        # Core State
        self.state = {
            'frame_count': 0,
            'pitch': 0.0,
            'raw_pitch': 0.0,
            'covariance': 10.0,
            'confidence': 0.0,
            'stability': 0.0,
            'rms': 0.0,
            'onset_strength': 0.0,
            'pitch_reliability': 0.0,
        }

        # === Musical Intelligence State ===
        self.note_history: deque[Note] = deque(maxlen=self.note_history_length)
        self.note_buffer: deque[Note] = deque(maxlen=32)
        self.current_note: Note | None = None

        self.mode_probs = np.full(7, 1.0 / 7)        # ← ADD THIS
        self.modes = ["Ionian", "Dorian", "Phrygian", "Lydian",
                     "Mixolydian", "Aeolian", "Locrian"]
        self.key_history = []

        self.last_pitch = 0.0
        self.current_tempo = self.default_tempo
        self._low_energy_frames = 0

        if self.use_stateest:
            self._init_3state_kalman()

        self.logger.info("✅ Estimation initialized with Phase 2.1 (History + Modal)")


    def _init_3state_kalman(self):
        try:
            F = np.eye(3)
            Q = np.diag([0.018, 0.006, 0.003])
            H = np.array([[1.0, 0.0, 0.0]])
            R = np.array([[0.6]])
            self.pitch_kalman = stateest.KalmanFilter(F, Q, H, R, np.zeros((3, 1)))
            self.pitch_kalman.init(np.zeros(3), np.eye(3) * 8.0)
        except Exception as e:
            self.logger.warning(f"3-State Kalman init failed: {e}")
            self.pitch_kalman = None


    def update(self, features: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        self.state['frame_count'] = self.frame_count

        # Extract features once
        raw_pitch = features.get('pitch', 0.0)
        y_in_conf = features.get('pitch_confidence', 0.0)
        rms = features.get('rms', 0.0)
        onset = features.get('onset_strength', 0.0)

        self.state['raw_pitch'] = raw_pitch
        self.state['rms'] = rms
        self.state['onset_strength'] = onset
        self.state['confidence'] = y_in_conf

        note_changed = self._detect_note_change()
        note_off = self._detect_note_off()

        # Kalman Update
        kalman_start = time.perf_counter()
        filtered_pitch = raw_pitch
        covariance = 10.0
        kalman_updated = False

        if self.pitch_kalman is not None and raw_pitch > 40.0:
            if note_changed:
                recent_pitches = self._get_recent_pitches(3)
                self.pitch_kalman.init(
                    np.array([raw_pitch, recent_pitches[0], recent_pitches[1]]),
                    np.eye(3) * 12.0
                )

            if y_in_conf > 0.32 and not note_off:
                self.pitch_kalman.update(np.array([raw_pitch]))
                s, P = self.pitch_kalman.get_prediction_and_variance()
                filtered_pitch = float(s[0])
                covariance = float(P[0, 0])
                kalman_updated = True
            else:
                if self.pitch_kalman is not None:
                    s, P = self.pitch_kalman.get_prediction_and_variance()
                    filtered_pitch = float(s[0])
                    covariance = float(P[0, 0])

        self.state['pitch'] = filtered_pitch
        self.state['covariance'] = covariance

        if kalman_updated and y_in_conf > 0.4:
            if self.current_note is None or not self.current_note.is_on:
                self.current_note = Note(
                    pitch=filtered_pitch,
                    start_time=time.time(),
                    confidence=y_in_conf
                )

        # Music Tracking
        if self.enable_music_tracking:
            if note_changed or note_off:
                self._commit_note_to_history()

                # Start new note only on good signal
                if self.state['pitch'] > 70.0 and self.state['confidence'] > 0.45:
                    self.current_note = Note(
                        pitch=self.state['pitch'],
                        start_time=time.time(),
                        confidence=self.state['confidence']
                    )

            elif self.frame_count % 8 == 0 and len(self.note_history) > 0:
                mode_probs = self._update_mode_from_notes()
                chord_obs = self._estimate_chord_from_history(features)
                self.state['chord'] = chord_obs['chord']
                self.state['chord_quality'] = chord_obs.get('quality')
                self.state['chord_confidence'] = chord_obs['confidence']
                self.state['mode'] = self.modes[np.argmax(mode_probs)]
                self.state['mode_probs'] = mode_probs.tolist()

        # Always update for next frame
        self.last_pitch = self.state['pitch']

        # Reliability & stability
        cov = self.state.get('covariance', 6.0)
        reliability = max(0.0, min(1.0, 1.22 - (cov / 6.8)))
        if raw_pitch < 130:
            reliability *= 0.84
        if onset > 0.32:
            reliability = min(1.0, reliability + 0.18)

        self.state['pitch_reliability'] = float(reliability)

        if onset > 0.22:
            self.state['stability'] = min(1.0, self.state.get('stability', 0.0) + 0.28)
        else:
            self.state['stability'] = max(0.25, self.state.get('stability', 0.0) - 0.12)

        return self.state


    def _detect_note_change(self) -> bool:
        """Robust note change detection that respects silence."""
        current_pitch = self.state['pitch']
        onset = self.state['onset_strength']
        rms = self.state['rms']
        confidence = self.state['confidence']

        # Strong silence gate first
        if rms < 0.012 or confidence < 0.35 or current_pitch < 65.0:
            return False

        pitch_jump = abs(current_pitch - self.last_pitch)

        # Dynamic semitone threshold (~2.2 semitones)
        semitone_threshold = current_pitch * (2 ** (2.2 / 12.0) - 1.0)

        # Require significant movement OR very strong onset
        significant_movement = pitch_jump > max(semitone_threshold, 12.0)
        strong_onset = onset > 0.50

        if significant_movement or strong_onset:
            if self.debug_logging:
                self.logger.debug(f"Note CHANGE: jump={pitch_jump:.1f}Hz "
                                  f"(thresh≈{semitone_threshold:.1f}Hz), onset={onset:.3f}, rms={rms:.4f}")
            return True

        return False


    def _detect_note_off(self) -> bool:
        rms = self.state['rms']
        onset = self.state['onset_strength']
        pitch_conf = self.state['confidence']

        prev_rms = self.state.get('rms', 0.0)
        prev_conf = self.state.get('confidence', 0.0)

        rms_drop = prev_rms > 0.018 and rms < 0.009
        low_energy = rms < 0.010 and onset < 0.12
        confidence_drop = prev_conf > 0.55 and pitch_conf < 0.40

        if low_energy or rms_drop or confidence_drop:
            self._low_energy_frames += 1
        else:
            self._low_energy_frames = 0

        is_note_off = (self._low_energy_frames == 3) or rms_drop

        if is_note_off and self.last_pitch > 40.0 and self.debug_logging:
            self.logger.debug(f"Note OFF | rms={rms:.4f} onset={onset:.3f} conf={pitch_conf:.3f}")

        return is_note_off


    def _get_recent_pitches(self, n: int = 3) -> list[float]:
        if not self.note_buffer:
            return [0.0] * n
        recent = [note.pitch for note in list(self.note_buffer)[-n:]]
        while len(recent) < n:
            recent.append(recent[-1] if recent else 0.0)
        return recent

    def _commit_note_to_history(self):
        """Finalize and commit/reject the current note only."""
        if self.current_note is None or not self.current_note.is_on:
            return

        duration_sec = time.time() - self.current_note.start_time
        seconds_per_beat = 60.0 / self.current_tempo if self.current_tempo > 0 else 0.5
        duration_beats = duration_sec / seconds_per_beat

        self.current_note.finalize(duration_beats)

        note_name = self._freq_to_note_name(self.current_note.pitch)

        if self.current_note.is_valid() and duration_beats >= self.min_note_beats:
            self.note_history.append(self.current_note)
            self.note_buffer.append(self.current_note)

            if self.debug_logging:
                self.logger.debug(
                    f"Note committed: {note_name} ({self.current_note.pitch:.1f}Hz, "
                    f"{duration_beats:.2f}b, conf={self.current_note.confidence:.2f})"
                )
        elif self.debug_logging:
            reason = "invalid" if not self.current_note.is_valid() else f"too short ({duration_beats:.2f}b)"
            self.logger.debug(
                f"Note rejected: {note_name} ({self.current_note.pitch:.1f}Hz) ({reason})"
            )

        self.current_note = None


    # ==================== Keep your existing methods ====================
    def _update_mode_from_notes(self) -> np.ndarray:
        """Improved 7-mode analyzer with recency weighting and confidence."""
        if not self.note_history:
            return self.mode_probs.copy()

        pc_hist = np.zeros(12)
        total_weight = 0.0

        for entry in self.note_history:
            if entry.pitch < 60.0:
                continue
            midi = int(round(self._freq_to_midi(entry.pitch)))
            pc = midi % 12
            # Stronger recency + confidence weighting
            recency = 0.6 ** (len(self.note_history) - self.note_history.index(entry) - 1)
            weight = entry.weight * recency * entry.confidence
            pc_hist[pc] += weight
            total_weight += weight

        if total_weight < 0.1:
            return self.mode_probs.copy()

        tonic_pc = int(np.argmax(pc_hist))

        mode_templates = [
            [0, 2, 4, 5, 7, 9, 11],   # Ionian
            [0, 2, 3, 5, 7, 9, 10],   # Dorian
            [0, 1, 3, 5, 7, 8, 10],   # Phrygian
            [0, 2, 4, 6, 7, 9, 11],   # Lydian
            [0, 2, 4, 5, 7, 9, 10],   # Mixolydian
            [0, 2, 3, 5, 7, 8, 10],   # Aeolian
            [0, 1, 3, 5, 6, 8, 10],   # Locrian
        ]

        mode_scores = np.array([
            sum(pc_hist[(tonic_pc + deg) % 12] for deg in degrees)
            for degrees in mode_templates
        ])

        mode_probs = mode_scores / (np.sum(mode_scores) + 1e-8)

        # Stronger smoothing toward recent observation
        self.mode_probs = (0.75 * self.mode_probs + 0.25 * mode_probs)
        self.mode_probs /= np.sum(self.mode_probs)

        best_mode_idx = int(np.argmax(self.mode_probs))
        self.key_history.append((tonic_pc, best_mode_idx))

        if len(self.key_history) > self.note_history_length:
            self.key_history = self.key_history[-self.note_history_length:]

        if self.debug_logging and self.frame_count % 12 == 0:
            mode_name = self.modes[best_mode_idx]
            self.logger.debug(f"Mode: {mode_name} | Tonic: {['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][tonic_pc]}")

        return self.mode_probs


    def _estimate_chord_from_history(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Improved chord estimation using current mode context."""
        if not self.note_history:
            return {'chord': 'N.C.', 'quality': None, 'confidence': 0.0}

        pc_hist = np.zeros(12)
        for entry in self.note_history:
            if entry.pitch < 60.0:
                continue
            midi = int(round(self._freq_to_midi(entry.pitch)))
            pc = midi % 12
            pc_hist[pc] += entry.weight

        root_pc = int(np.argmax(pc_hist))
        note_names = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
        chord_name = note_names[root_pc]

        # Use current best mode for diatonic check
        mode_idx = int(np.argmax(self.mode_probs))
        mode_templates = [
            [0,2,4,5,7,9,11], [0,2,3,5,7,9,10], [0,1,3,5,7,8,10],
            [0,2,4,6,7,9,11], [0,2,4,5,7,9,10], [0,2,3,5,7,8,10],
            [0,1,3,5,6,8,10]
        ]
        scale = [(root_pc + d) % 12 for d in mode_templates[mode_idx]]  # better tonic assumption

        is_diatonic = root_pc in scale
        confidence = float(pc_hist[root_pc]) / (np.sum(pc_hist) + 1e-6)

        quality = "maj" if is_diatonic else "?"
        if mode_idx in (1, 5):      # Dorian / Aeolian
            quality = "m"

        return {
            'chord': f"{chord_name}{quality}",
            'quality': "major" if is_diatonic else "other",
            'confidence': min(0.95, confidence * 1.4),   # boost a bit
            'root_pc': root_pc
        }


    @staticmethod
    def _freq_to_midi(freq: float) -> float:
        if freq <= 0:
            return 0.0
        return 69 + 12 * np.log2(freq / 440.0)

    @staticmethod
    def _freq_to_note_name(freq: float) -> str:
        """Convert frequency (Hz) to scientific note name (e.g. A4, C#5, E3)."""
        if freq <= 0:
            return "???"
        midi = round(69 + 12 * np.log2(freq / 440.0))
        octave = midi // 12 - 1
        note_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        note = note_names[midi % 12]
        return f"{note}{octave}"