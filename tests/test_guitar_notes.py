import numpy as np
import soundfile as sf
import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from features import FeatureExtractor

# Standard guitar tuning (open strings in Hz)
OPEN_STRINGS = {
    'E6': 82.41,   # low E
    'A5': 110.00,  # A
    'D4': 146.83,  # D
    'G3': 196.00,  # G
    'B2': 246.94,  # B
    'E1': 329.63,  # high E
}

def filename_to_expected_freq(filename: str) -> float:
    """Calculate expected frequency from string + fret"""
    name = Path(filename).stem.upper()
    parts = name.split('_')
    if len(parts) < 2:
        return 0.0

    string_name = parts[0]
    try:
        fret = int(parts[1])
    except ValueError:
        fret = 0

    base_freq = OPEN_STRINGS.get(string_name, 0.0)
    if base_freq == 0.0:
        return 0.0

    # Calculate pitch at fret (each fret = 2^(1/12) semitone)
    return base_freq * (2 ** (fret / 12.0))

def test_guitar_notes():
    print("Podophile Guitar Single-Note Pitch Test (Correct String+Fret Mapping)")
    print("=" * 90)

    dataset_root = "datasets/guitar/acoustic"
    base_path = Path(dataset_root)
    if not base_path.exists():
        print(f"Error: {base_path} not found!")
        return

    extractor = FeatureExtractor(sample_rate=44100, debug=False)
    block_size = 512

    # Test important low/mid strings
    test_prefixes = ['E6', 'A5', 'G3', 'E1']

    total_tested = 0
    good_detections = 0

    for prefix in test_prefixes:
        print(f"\nTesting {prefix} string files:")
        note_files = sorted(base_path.glob(f"{prefix}_*.wav"))[:6]

        for wav_path in note_files:
            total_tested += 1
            try:
                audio, sr = sf.read(str(wav_path))
                if len(audio.shape) > 1:
                    audio = np.mean(audio, axis=1).astype(np.float32)

                expected_freq = filename_to_expected_freq(wav_path.name)

                detected_pitches = []
                confidences = []

                i = 0
                while i < len(audio) - block_size:
                    block = audio[i:i + block_size]
                    if len(block) < block_size:
                        block = np.pad(block, (0, block_size - len(block)), 'constant')

                    frame = {'audio': block, 'frame_id': i // block_size}
                    features = extractor.process(frame)

                    if features['rms'] > 0.015:
                        detected_pitches.append(features['pitch'])
                        confidences.append(features['pitch_confidence'])

                    i += block_size

                if detected_pitches:
                    median_pitch = np.median(detected_pitches)
                    avg_conf = np.mean([c for c in confidences if c > 0.4]) if any(c > 0.4 for c in confidences) else 0.0
                    error_hz = abs(median_pitch - expected_freq)

                    status = "GOOD" if error_hz < 10.0 and avg_conf > 0.60 else "weak"

                    print(f"  {wav_path.name:18s} | expected {expected_freq:6.1f} Hz → "
                          f"detected {median_pitch:6.1f} Hz  (error {error_hz:4.1f} Hz)  conf={avg_conf:.2f}  [{status}]")

                    if status == "GOOD":
                        good_detections += 1
                else:
                    print(f"  {wav_path.name:18s} | No significant energy")

            except Exception as e:
                print(f"  Error on {wav_path.name}: {e}")

    print("\n" + "="*90)
    print(f"Summary: {good_detections}/{total_tested} notes detected well (error < 10 Hz, conf > 0.60)")
    print("E6 = low E string, G3 = G string, etc.")

if __name__ == "__main__":
    test_guitar_notes()