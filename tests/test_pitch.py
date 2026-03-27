import sounddevice as sd
import numpy as np
import librosa
import time
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from ring_buffer import RingBuffer

def test_pitch():
    print("Podophile Pitch Detection Test - Full Guitar Range")
    print("Play single notes across the full range, especially high E6. Ctrl+C to stop.\n")

    sample_rate = 44100
    block_size = 512
    ring_buffer = RingBuffer(max_size=32)

    print("Using device: 0 (Scarlett 2i4)\n")

    def audio_callback(indata, frames, time_info, status):
        if status:
            print("Status:", status)
        ring_buffer.write(indata.flatten())

    try:
        with sd.InputStream(
            samplerate=sample_rate,
            blocksize=block_size,
            channels=1,
            dtype='float32',
            device=0,
            callback=audio_callback
        ):

            print(f"{'Pitch (Hz)':>10} | {'Note':>8} | Confidence | RMS")
            print("-" * 55)

            while True:
                audio = ring_buffer.read_last_n(n=2)
                if audio is None or len(audio) < 1024:
                    time.sleep(0.01)
                    continue

                audio = audio[-1024:]

                rms = float(np.sqrt(np.mean(audio ** 2)))

                try:
                    f0 = librosa.yin(
                        audio,
                        fmin=70.0,           # Low E2
                        fmax=1600.0,         # Extended to catch high E6 (~1318 Hz)
                        sr=sample_rate,
                        frame_length=1024,
                        hop_length=256,
                        trough_threshold=0.1
                    )

                    valid_f0 = f0[f0 > 0]
                    pitch = float(np.median(valid_f0)) if len(valid_f0) > 0 else 0.0
                    confidence = 0.78 if pitch > 70 else 0.0

                    if pitch > 70:
                        note_name = librosa.hz_to_note(pitch)
                        print(f"{pitch:10.1f} | {note_name:>8} | {confidence:.2f} | {rms:.3f}")
                    else:
                        print(f"{'<no pitch>':>10} | {'':>8} | {confidence:.2f} | {rms:.3f}")

                except Exception as e:
                    print(f"Pitch error: {e}")

                time.sleep(0.05)

    except KeyboardInterrupt:
        print("\n\nTest stopped.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_pitch()