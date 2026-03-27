import sounddevice as sd
import numpy as np
from typing import Dict, Any

class AudioIO:
    """
    Real audio input for guitar using sounddevice.
    Uses blocking read for simplicity in the MVP.
    """
    def __init__(self, sample_rate: int = 44100, block_size: int = 512, device: int | None = None):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.device = device  # 0 = Scarlett 2i4, None = default
        self.frame_count = 0
        self.stream = None

        print("Available audio devices:")
        print(sd.query_devices())
        if device is not None:
            print(f"Using specified device: {device}")
        else:
            print("Using default audio device")

    def start(self):
        """Start the input stream."""
        try:
            self.stream = sd.InputStream(
                samplerate=self.sample_rate,
                blocksize=self.block_size,
                channels=1,                    # Mono for guitar
                dtype='float32',
                device=self.device
            )
            self.stream.start()
            print(f"✅ Audio stream started @ {self.sample_rate} Hz, block size {self.block_size}")
            print("   → Play your guitar now!")
        except Exception as e:
            print(f"❌ Failed to start audio stream: {e}")

    def read(self) -> Dict[str, Any]:
        """Read one block of audio (blocking)."""
        self.frame_count += 1

        try:
            # Correct way to read from sounddevice stream
            audio_data, overflowed = self.stream.read(self.block_size)

            if overflowed:
                print("⚠️ Audio buffer overflow - consider larger block_size")

            audio_data = audio_data.flatten()

            rms = float(np.sqrt(np.mean(audio_data ** 2)))
            peak = float(np.max(np.abs(audio_data)))
            # Crude onset proxy for now
            onset_strength = min(1.0, rms * 12.0)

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
            # Return silent frame as fallback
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
        """Stop the audio stream."""
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None
            print("🛑 Audio stream stopped")