import mido
import threading
import time
from typing import Optional

import mido
import threading
import time
from typing import Optional

class THICMIDI:
    """
    MIDI output handler for THIC.
    Cleaned up to handle partial initialization and unexpected config keys.
    """
    def __init__(
        self,
        port_name: str = "Daisy Seed Built In",
        channel: int = 1,
        default_velocity: int = 95,
        cc1_wet_level: int = 90,
        send_interval_ms: int = 60,
        enabled: bool = True,
        **kwargs,                    # ← ignore extra config keys like bypass_state_machine
    ):
        self.enabled = enabled
        self.port_name = port_name
        self.channel = channel - 1   # mido uses 0-based
        self.default_velocity = default_velocity
        self.cc1_wet_level = cc1_wet_level
        self.send_interval_ms = send_interval_ms

        self._port: Optional[mido.ports.BaseOutput] = None
        self._active_note: Optional[int] = None
        self._cc1_last_sent = None
        self._cc_thread = None
        self._cc_thread_stop = threading.Event()

        if self.enabled:
            self._open_port()
            self._start_cc1_thread()

    def _open_port(self):
        try:
            available = mido.get_output_names()
            if self.port_name not in available:
                print(f"⚠️  THIC MIDI port '{self.port_name}' not found. Available: {available}")
                self.enabled = False
                return
            self._port = mido.open_output(self.port_name)
            print(f"✅ THIC MIDI opened: {self.port_name}")
        except Exception as e:
            print(f"❌ Failed to open MIDI port '{self.port_name}': {e}")
            self.enabled = False

    def _start_cc1_thread(self):
        def cc1_sender():
            while not self._cc_thread_stop.is_set():
                if self.enabled and self._port:
                    self.send_cc(1, self.cc1_wet_level)
                time.sleep(self.send_interval_ms / 1000.0)

        self._cc_thread = threading.Thread(target=cc1_sender, daemon=True)
        self._cc_thread.start()

    def send_note_on(self, midi_note: int, velocity: int = None):
        if not self.enabled or self._port is None:
            return
        if velocity is None:
            velocity = self.default_velocity
        if self._active_note == midi_note:
            return

        if self._active_note is not None:
            self.send_note_off(self._active_note)

        msg = mido.Message("note_on", channel=self.channel, note=midi_note, velocity=velocity)
        self._port.send(msg)
        self._active_note = midi_note

    def send_note_off(self, midi_note: int):
        if not self.enabled or self._port is None:
            return
        msg = mido.Message("note_off", channel=self.channel, note=midi_note, velocity=0)
        self._port.send(msg)
        if self._active_note == midi_note:
            self._active_note = None

    def send_cc(self, cc: int, value: int):
        if not self.enabled or self._port is None:
            return
        if cc == 1 and self._cc1_last_sent == value:
            return
        msg = mido.Message("control_change", channel=self.channel, control=cc, value=value)
        self._port.send(msg)
        if cc == 1:
            self._cc1_last_sent = value

    def close(self):
        self._cc_thread_stop.set()
        if self._cc_thread is not None:
            self._cc_thread.join(timeout=0.5)
        if self._port is not None:
            self._port.close()
            self._port = None

    def __del__(self):
        self.close()