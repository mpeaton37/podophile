import numpy as np
import soundfile as sf
from pathlib import Path

def analyze_file(filepath):
    audio, sr = sf.read(str(filepath))
    if len(audio.shape) > 1:
        audio = np.mean(audio, axis=1)
    
    rms = float(np.sqrt(np.mean(audio**2)))
    duration = len(audio) / sr
    
    print(f"\nFile: {filepath.name}")
    print(f"  Duration: {duration:.2f}s")
    print(f"  RMS: {rms:.5f}")
    print(f"  Max amp: {np.max(np.abs(audio)):.4f}")
    
    # Rough pitch estimate using autocorrelation (simple but reliable for verification)
    corr = np.correlate(audio, audio, mode='full')
    corr = corr[len(corr)//2:]
    d = np.diff(corr)
    start = np.argmax(d > 0)
    peak = np.argmax(corr[start:]) + start
    if peak > 10:
        freq = sr / peak
        print(f"  Rough autocorrelation pitch: {freq:.1f} Hz")

# Check the weak ones
base = Path("datasets/guitar/acoustic")
weak_files = [
    "E6_10_1.wav", "A5_10_1.wav", "G3_10_1.wav", "E1_10_1.wav"
]

for f in weak_files:
    path = base / f
    if path.exists():
        analyze_file(path)
    else:
        print(f"Missing: {f}")