import sounddevice as sd
import numpy as np
import time

print("🎸 Audio Level Test - Scarlett 2i4")
print("Play your guitar and watch the RMS values.\n")
print("Press Ctrl+C to stop.\n")

try:
    # Use device=0 for Scarlett, or None for default
    with sd.InputStream(samplerate=44100, blocksize=1024, channels=1, dtype='float32', device=0) as stream:
        print("Stream started. Play now!\n")
        print("Frame | RMS     | Peak")
        print("-" * 30)

        frame = 0
        while True:
            data, overflowed = stream.read(1024)
            rms = float(np.sqrt(np.mean(data ** 2)))
            peak = float(np.max(np.abs(data)))

            print(f"{frame:5d} | {rms:.5f} | {peak:.5f}", end="\r")
            frame += 1
            time.sleep(0.01)   # small delay for readability

except KeyboardInterrupt:
    print("\n\nTest stopped by user.")
except Exception as e:
    print(f"\nError: {e}")