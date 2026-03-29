import sounddevice as sd
import numpy as np
from typing import Dict, Any
from ring_buffer import RingBuffer
import yaml
import os
from logger import setup_logger

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

class AudioIO:
    def __init__(self, config=None):
        self.logger = setup_logger("audio_io")
        if config is None:
            config = load_config()
        audio_cfg = config.get("audio_io", {})
        self.sample_rate = audio_cfg.get("sample_rate", 44100)
        self.block_size = audio_cfg.get("block_size", 512)
        self.device = audio_cfg.get("device", None)
        self.frame_count = 0
        self.ring_buffer = RingBuffer(max_size=audio_cfg.get("ring_buffer_size", 32))
        self.stream = None

    def start(self):
        try:
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                blocksize=self.block_size,
                channels=1,
                dtype='float32',
                device=self.device,
                callback=self._audio_callback
            )
            self.stream.start()
            self.logger.info(f"Real-time audio stream started @ {self.sample_rate} Hz, block size {self.block_size}")
        except Exception as e:
            self.logger.error(f"Failed to start audio stream: {e}")

    def _audio_callback(self, indata, frames, time_info, status):
        if status:
            self.logger.warning(f"Audio callback status: {status}")
        self.frame_count += 1
        self.ring_buffer.write(indata.flatten())

    def read(self) -> Dict[str, Any]:
        """Return latest audio data by combining last 2 blocks (1024 samples)."""
        self.frame_count += 1

        combined = self.ring_buffer.read_last_n(n=2)

        if combined is None or len(combined) < 1024:
            # Fallback silent frame
            audio_data = np.zeros(1024, dtype=np.float32)
        else:
            audio_data = combined[-1024:]   # take last 1024 samples

        rms = float(np.sqrt(np.mean(audio_data ** 2)))
        peak = float(np.max(np.abs(audio_data)))
        onset_strength = min(1.0, rms * 12.0)

        self.logger.debug(f"Read audio frame {self.frame_count}: rms={rms:.4f}, peak={peak:.4f}, onset_strength={onset_strength:.4f}")

        return {
            'audio': audio_data.tolist(),
            'frame_id': self.frame_count,
            'sample_rate': self.sample_rate,
            'block_size': self.block_size,
            'rms': rms,
            'onset_strength': onset_strength,
            'peak': peak,
            'effective_length': len(audio_data)
        }

    def stop(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None
            self.logger.info("Audio stream stopped")
