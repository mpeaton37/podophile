import numpy as np
import soundfile as sf
import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from features import FeatureExtractor
from recognition import Recognition

def test_recognition_hooks():
    print("Podophile Hook Detection Validation Test - With Full Reset")
    print("=" * 90)

    dataset_root = "datasets/guitar/acoustic"
    base_path = Path(dataset_root)
    if not base_path.exists():
        print(f"Error: {base_path} not found!")
        return

    test_cases = [
        ('E6_0', 'LowE_riff'),
        ('A5_0', 'A_section'),
        ('G3_0', 'G_riff'),
        ('E6_10', 'None'),
        ('E6_11', 'None'),
        ('A5_10', 'G_riff'),
        ('A5_11', 'None'),
        ('G3_10', 'None'),
        ('G3_11', 'None'),
    ]

    total_files = 0
    correct = 0

    for prefix, expected_hook in test_cases:
        print(f"\nTesting {prefix}* → expected: {expected_hook}")
        note_files = sorted(base_path.glob(f"{prefix}*.wav"))[:6]

        for wav_path in note_files:
            total_files += 1

            # Create fresh instances for every file
            extractor = FeatureExtractor(sample_rate=44100, debug=False)
            recognizer = Recognition()

            try:
                audio, sr = sf.read(str(wav_path))
                if len(audio.shape) > 1:
                    audio = np.mean(audio, axis=1).astype(np.float32)

                detected_hooks = []
                i = 0
                while i < len(audio) - 512:
                    block = audio[i:i + 512]
                    if len(block) < 512:
                        block = np.pad(block, (0, 512 - len(block)), 'constant')

                    frame = {'audio': block, 'frame_id': i // 512}
                    features = extractor.process(frame)
                    candidate, conf = recognizer.recognize(features)

                    if conf > 0.55:
                        detected_hooks.append(candidate)

                    i += 512

                final_hook = max(set(detected_hooks), key=detected_hooks.count) if detected_hooks else "None"

                status = "CORRECT" if final_hook == expected_hook else f"wrong ({final_hook})"
                if status == "CORRECT":
                    correct += 1

                print(f"  {wav_path.name:18s} → {final_hook:12s}  [{status}]")

            except Exception as e:
                print(f"  Error on {wav_path.name}: {e}")

    print("\n" + "="*90)
    print(f"Summary: {correct}/{total_files} cases behaved as expected")

if __name__ == "__main__":
    test_recognition_hooks()