import sounddevice as sd
import numpy as np
from typing import Dict, Any

class AudioIO:
    """
    Real audio input optimized for lower CPU load.
    Using 22050 Hz sample rate as requested.
    """
    def __init__(self, sample_rate: int = 22050, block_size: int = 2048, device: int | None = None):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.device = device
        self.frame_count = 0
        self.stream = None
        self.overflow_count = 0

    def start(self):
        try:
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                blocksize=self.block_size,
                channels=1,
                dtype='float32',
                device=self.device
            )
            self.stream.start()
            print(f"✅ Audio stream started @ {self.sample_rate} Hz, block size {self.block_size}")
            print("   → Play your guitar now!")
        except Exception as e:
            print(f"❌ Failed to start audio stream: {e}")

    def read(self) -> Dict[str, Any]:
        self.frame_count += 1

        try:
            audio_data, overflowed = self.stream.read(self.block_size)

            if overflowed:
                self.overflow_count += 1
                if self.overflow_count % 8 == 0:   # don't spam
                    print(f"⚠️ Audio buffer overflow ({self.overflow_count} total)")

            audio_data = audio_data.flatten()

            rms = float(np.sqrt(np.mean(audio_data ** 2)))
            peak = float(np.max(np.abs(audio_data)))
            onset_strength = min(1.0, rms * 10.0)

            return {
                'audio': audio_data.tolist(),
                'frame_id': self.frame_count,
                'sample_rate': self.sample_rate,
                'block_size': self.block_size,
                'rms': rms,
                'onset_strength': onset_strength,
                'peak': peak
            }
        except Exception as e:
            print(f"Audio read error: {e}")
            return {
                'audio': [0.0] * self.block_size,
                'frame_id': self.frame_count,
                'sample_rate': self.sample_rate,
                'block_size': self.block_size,
                'rms': 0.0,
                'onset_strength': 0.0,
                'peak': 0.0
            }

    def stop(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None
            print(f"🛑 Audio stream stopped ({self.overflow_count} overflows total)")