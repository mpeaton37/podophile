import mido
import threading
import time
from typing import Optional

class THICMIDI:
    """
    MIDI output handler for THIC (Thickening Intelligent Guitar Processor).
    Sends MIDI Note On/Off and CC messages according to THIC ICD.
    """

    def __init__(
        self,
        port_name: str = "Daisy Seed Built In",
        channel: int = 1,
        default_velocity: int = 95,
        cc1_wet_level: int = 90,
        send_interval_ms: int = 50,
        enabled: bool = True,
        logger=None,
    ):
        self.enabled = enabled
        self.port_name = port_name
        self.channel = channel - 1  # mido uses 0-based channels
        self.default_velocity = default_velocity
        self.cc1_wet_level = cc1_wet_level
        self.send_interval_ms = send_interval_ms
        self.logger = logger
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
            available_ports = mido.get_output_names()
            if self.port_name not in available_ports:
                raise RuntimeError(
                    f"THIC MIDI port '{self.port_name}' not found. Available: {available_ports}"
                )
            self._port = mido.open_output(self.port_name)
            if self.logger:
                self.logger.info(f"Opened MIDI output port: {self.port_name}")
        except Exception as e:
            if self.logger:
                self.logger.error(f"Failed to open MIDI port: {e}")
            else:
                print(f"Failed to open MIDI port: {e}")
            self.enabled = False

    def _start_cc1_thread(self):
        def cc1_sender():
            while not self._cc_thread_stop.is_set():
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
            return  # Don't resend same note
        # Send Note Off for previous note if needed
        if self._active_note is not None:
            self.send_note_off(self._active_note)
        msg = mido.Message(
            "note_on",
            channel=self.channel,
            note=midi_note,
            velocity=velocity,
        )
        self._port.send(msg)
        self._active_note = midi_note
        if self.logger:
            self.logger.debug(f"Sent Note On: {midi_note} vel={velocity}")

    def send_note_off(self, midi_note: int):
        if not self.enabled or self._port is None:
            return
        msg = mido.Message(
            "note_off",
            channel=self.channel,
            note=midi_note,
            velocity=0,
        )
        self._port.send(msg)
        if self.logger:
            self.logger.debug(f"Sent Note Off: {midi_note}")
        if self._active_note == midi_note:
            self._active_note = None

    def send_cc(self, cc: int, value: int):
        if not self.enabled or self._port is None:
            return
        # Only send if value changed or enough time has passed
        if cc == 1 and self._cc1_last_sent == value:
            return
        msg = mido.Message(
            "control_change",
            channel=self.channel,
            control=cc,
            value=value,
        )
        self._port.send(msg)
        if cc == 1:
            self._cc1_last_sent = value
        if self.logger:
            self.logger.debug(f"Sent CC{cc}: {value}")

    def close(self):
        self._cc_thread_stop.set()
        if self._cc_thread is not None:
            self._cc_thread.join(timeout=1.0)
        if self._port is not None:
            self._port.close()
            if self.logger:
                self.logger.info("Closed MIDI output port.")

    def __del__(self):
        self.close()
