import yaml
import os
from notes import freq_to_midi_note

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config/config.yaml")
    if not os.path.exists(config_path):
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.yaml")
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
        self.current_midi_note = -1
        self.note_hold_frames = 0

        # THIC Direct Mode
        self.thic_midi = thic_midi
        self.thic_enabled = thic_cfg.get("enabled", False)
        self.bypass_state_machine = thic_cfg.get("bypass_state_machine", False)

        # Only used in full mode
        self.confidence_threshold = sm_cfg.get("confidence_threshold", 0.60)
        self.min_candidate_frames = sm_cfg.get("min_candidate_frames", 4)

        if self.bypass_state_machine:
            print("🚀 THIC Direct Mode enabled — bypassing most state machine logic")

    def _send_note(self, pitch: float, reliability: float, rms: float):
        if not self.thic_enabled or self.thic_midi is None:
            return

        midi_note = freq_to_midi_note(pitch)
        if midi_note < 0 or midi_note > 127:
            self._send_note_off()
            return

        if rms < 0.012 or reliability < 0.45:
            self._send_note_off()
            return

        if midi_note != self.current_midi_note:
            self.note_hold_frames += 1
            if self.note_hold_frames >= 2:          # very fast in direct mode
                velocity = int(70 + reliability * 55)
                self.thic_midi.send_note_on(midi_note, velocity=velocity)
                self.current_midi_note = midi_note
                print(f"🎸 THIC Direct → MIDI {midi_note} ({pitch:.1f} Hz) rel={reliability:.3f}")
        else:
            self.note_hold_frames = max(0, self.note_hold_frames - 1)

    def _send_note_off(self):
        if self.current_midi_note != -1 and self.thic_midi:
            self.thic_midi.send_note_off(self.current_midi_note)
            self.current_midi_note = -1

    def transition(self, estimation_state: dict) -> str:
        self.frame_count += 1
        pitch = estimation_state.get('pitch', 0.0)
        reliability = estimation_state.get('pitch_reliability', 0.5)
        rms = estimation_state.get('rms', 0.0)

        if self.bypass_state_machine:
            # Direct path for THIC
            self._send_note(pitch, reliability, rms)
            return "Playing"                     # fake state for compatibility

        # === Original full state machine logic (unchanged) ===
        # ... (keep your existing logic here for when bypass=False)

        return self.state

    def close(self):
        self._send_note_off()
        if self.thic_midi:
            self.thic_midi.close()