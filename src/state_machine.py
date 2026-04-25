import yaml
import os
from notes import freq_to_midi_note

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

class StateMachine:
    def __init__(self, config=None, thic_midi=None):
        if config is None:
            config = load_config()
        sm_cfg = config.get("state_machine", {})
        thic_cfg = config.get("thic_midi", {})

        self.state = 'Idle'
        self.frame_count = 0
        self.candidate_frames = 0
        self.playing_frames = 0
        self.current_candidate = None
        self.current_midi_note = -1

        self.confidence_threshold = sm_cfg.get("confidence_threshold", 0.65)
        self.hysteresis_low = sm_cfg.get("hysteresis_low", 0.48)
        self.stability_threshold = sm_cfg.get("stability_threshold", 0.55)
        self.min_candidate_frames = sm_cfg.get("min_candidate_frames", 6)
        self.min_rms = sm_cfg.get("min_rms", 0.008)

        # THIC MIDI integration
        self.thic_midi = thic_midi
        self.thic_enabled = thic_cfg.get("enabled", False)

        self.min_note_hold_frames = sm_cfg.get("min_note_hold_frames", 4)
        self.half_step_hold_frames = sm_cfg.get("half_step_hold_frames", 2)
        self.low_note_min_conf = sm_cfg.get("low_note_min_conf", 0.48)
        self.normal_min_conf = sm_cfg.get("normal_min_conf", 0.50)
        self.rms_gate_multiplier = sm_cfg.get("rms_gate_multiplier", 1.3)

    def _send_note(self, pitch: float, confidence: float, rms: float):
        if not self.thic_enabled or self.thic_midi is None:
            return

        midi_note = freq_to_midi_note(pitch)
        if midi_note < 0 or midi_note > 127:
            self._send_note_off()
            return

        min_conf = self.low_note_min_conf if midi_note <= 52 else self.normal_min_conf

        if rms < self.min_rms * self.rms_gate_multiplier or confidence < min_conf:
            self.note_hold_frames = 0
            self._send_note_off()
            return

        pitch_diff = abs(midi_note - self.current_midi_note)

        if pitch_diff >= 1 or self.current_midi_note == -1:
            self.note_hold_frames += 1
            
            required_hold = self.half_step_hold_frames if pitch_diff == 1 else self.min_note_hold_frames
            
            if self.note_hold_frames >= required_hold:
                velocity = int(70 + confidence * 50)
                self.thic_midi.send_note_on(midi_note, velocity=velocity)
                self.current_midi_note = midi_note
                print(f"🎸 THIC → MIDI {midi_note} ({pitch:.1f} Hz) diff={pitch_diff} hold={self.note_hold_frames}")
        else:
            self.note_hold_frames = max(0, self.note_hold_frames - 1)

    def _send_note_off(self):
        if self.current_midi_note != -1 and self.thic_midi:
            self.thic_midi.send_note_off(self.current_midi_note)
            print(f"🎸 THIC → Note Off MIDI {self.current_midi_note}")
            self.current_midi_note = -1

    def transition(self, estimation_state: dict) -> str:
        self.frame_count += 1
        conf = estimation_state.get('confidence', 0.0)
        stab = estimation_state.get('stability', 0.0)
        rms = estimation_state.get('rms', 0.0)
        pitch = estimation_state.get('pitch', 0.0)          # ← important!
        candidate = estimation_state.get('candidate', 'unknown')

        prev_state = self.state
        is_quiet = rms < self.min_rms

        # === THIC MIDI Logic ===
        if self.state in ('Candidate', 'Locked', 'Playing'):
            self._send_note(pitch, conf, rms)
        else:
            self._send_note_off()

        # === Existing state logic (unchanged except small tweaks) ===
        if self.state == 'Idle':
            self.state = 'Armed'

        elif self.state == 'Armed':
            if not is_quiet and (conf > 0.38 or rms > 0.05):
                self.state = 'Candidate'
                self.candidate_frames = 1

        elif self.state == 'Candidate':
            self.candidate_frames += 1
            if not is_quiet and conf >= self.confidence_threshold and stab >= self.stability_threshold:
                if self.candidate_frames >= self.min_candidate_frames:
                    self.state = 'Locked'
                    self.current_candidate = candidate
            elif is_quiet or conf < 0.35:
                self.state = 'Armed'
                self.candidate_frames = 0

        elif self.state in ('Locked', 'Playing'):
            if not is_quiet and conf > self.hysteresis_low and stab > 0.50:
                self.state = 'Playing'
                self.playing_frames += 1
            else:
                self.state = 'Recovery'

        elif self.state == 'Recovery':
            if not is_quiet and conf > self.confidence_threshold and stab > self.stability_threshold:
                self.state = 'Playing'
            elif is_quiet or conf < 0.40:
                self.state = 'Armed'
                self.candidate_frames = 0
                self.current_candidate = None

        if self.state != prev_state:
            print(f"[{self.frame_count:3d}] {prev_state:10} → {self.state:10} "
                  f"conf={conf:.3f} stab={stab:.3f} rms={rms:.5f} pitch={pitch:.1f}")

        return self.state

    def close(self):
        """Clean shutdown."""
        self._send_note_off()
        if self.thic_midi:
            self.thic_midi.close()