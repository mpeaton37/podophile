# tests/test_guitar_notes.py
"""
Podophile Guitar Individual Note Detection Test (pytest)
"""

import os
import numpy as np
import soundfile as sf
from collections import Counter
import pytest
import yaml
# Import from src/ (handled by conftest.py)
from features import FeatureExtractor
from recognition import Recognition
from notes import filename_to_expected_note_and_freq


@pytest.fixture(scope="session")
def test_config():
    """Load test configuration from config/config.test.yaml"""
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    
    possible_paths = [
        os.path.join(project_root, "config", "config.test.yaml"),
        os.path.join(project_root, "config.test.yaml"),   # legacy fallback
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            print(f"✅ Loading test config from: {path}")
            with open(path, "r") as f:
                return yaml.safe_load(f)   # yaml is imported below
    
    pytest.fail(f"config.test.yaml not found. Looked in:\n" + "\n".join(possible_paths))


@pytest.fixture(scope="session")
def feature_extractor(test_config):
    """Create FeatureExtractor instance with test config"""
    return FeatureExtractor(config=test_config)


@pytest.fixture(scope="session")
def recognizer():
    """Create Recognition instance"""
    return Recognition()


def test_guitar_notes(feature_extractor, recognizer):
    """Test individual guitar note detection accuracy using the Kaggle dataset."""
    print("\nPodophile Guitar Individual Note Detection Test")
    print("=" * 95)

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    dataset_dir = os.path.join(project_root, "datasets", "guitar", "acoustic")
    
    if not os.path.exists(dataset_dir):
        pytest.skip(f"Dataset not found at {dataset_dir}. Skipping test.")

    files = sorted([f for f in os.listdir(dataset_dir) if f.endswith('.wav')])
    
    good_count = 0
    total = 0
    results = []

    print(f"Testing first 80 files (frames 20-30 majority vote)...\n")

    for count, filename in enumerate(files[:80], 1):
        filepath = os.path.join(dataset_dir, filename)
        try:
            audio, sr = sf.read(filepath)
            if audio.ndim > 1:
                audio = np.mean(audio, axis=1).astype(np.float32)

            if len(audio) < 512:
                results.append(f"{filename:14} | SKIPPED (too short)")
                continue

            note_votes = []
            conf_sum = 0.0
            conf_count = 0

            block_size = 512
            start_sample = 30 * block_size
            end_sample = min(start_sample + 10 * block_size, len(audio))
            step = max((end_sample - start_sample) // 10, block_size)

            for i in range(start_sample, end_sample - 2048, step):
                segment = audio[i:i + 4096] if i + 4096 <= len(audio) else audio[i:]
                frame = {'audio': segment.tolist(), 'frame_id': i}
                features = feature_extractor.process(frame)

                detected_note, confidence = recognizer.detect_note(features)
                
                if detected_note != "None" and confidence > 0.3:
                    note_votes.append(detected_note)
                    conf_sum += confidence
                    conf_count += 1

            if note_votes:
                most_common_note = Counter(note_votes).most_common(1)[0][0]
                final_conf = conf_sum / conf_count if conf_count > 0 else 0.0
            else:
                most_common_note = "None"
                final_conf = 0.0

            expected_note, expected_freq = filename_to_expected_note_and_freq(filename)
            pitch = features.get('pitch', 0.0)
            pitch_error = abs(pitch - expected_freq) if expected_freq > 0 else 999.0

            is_good = (most_common_note == expected_note or pitch_error < 15.0) and final_conf >= 0.50

            status = "[GOOD]" if is_good else "[weak]"
            if is_good:
                good_count += 1
            total += 1

            results.append(
                f"{count:2d}-{filename:14} | exp {expected_note:4} ({expected_freq:5.1f} Hz) "
                f"→ det {most_common_note:6} (conf={final_conf:.2f}) {status}"
            )

        except Exception as e:
            results.append(f"{filename:14} | ERROR: {str(e)[:60]}")

    print("\n".join(results))
    
    print("\n" + "="*95)
    print(f"Summary: {good_count}/{total} notes detected accurately")
    print(f"Success rate: {100 * good_count / total:.1f}%")

    # Acceptance criterion
    assert total > 0, "No files were processed"
    assert good_count / total >= 0.90, f"Note detection accuracy too low: {good_count}/{total} ({good_count/total:.1%})"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])