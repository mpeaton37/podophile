# tests/test_guitar_notes.py
import os
import numpy as np
import soundfile as sf
import sys
from collections import Counter
import yaml

# Add src to path so we can import cleanly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from features import FeatureExtractor
from recognition import Recognition
from notes import filename_to_expected_note_and_freq

def load_test_config():
    # Always reference config.test.yaml for this test
    config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'config.test.yaml'))
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def test_guitar_notes():
    print("Podophile Guitar Individual Note Detection Test")
    print("=" * 95)
    
    dataset_dir = "./datasets/guitar/acoustic"
    if not os.path.exists(dataset_dir):
        print(f"❌ Dataset not found at {dataset_dir}")
        return

    # Load test config and pass to FeatureExtractor
    config = load_test_config()
    recognizer = Recognition()
    extractor = FeatureExtractor(config=config)
    
    files = sorted([f for f in os.listdir(dataset_dir) if f.endswith('.wav')])
    
    good_count = 0
    total = 0
    results = []
    
    print(f"Testing first 80 files (frames 20-30 majority vote)...\n")
    count= 0 
    for filename in files:
        filepath = os.path.join(dataset_dir, filename)
        count = count+1 
        try:
            audio, sr = sf.read(filepath)
            if audio.ndim > 1:
                audio = np.mean(audio, axis=1).astype(np.float32)
            
            if len(audio) < 512:
                results.append(f"{filename:14} | SKIPPED (too short)")
                continue

            # Take frames 20-30 (after transient, 10 blocks)
            note_votes = []
            conf_sum = 0.0
            conf_count = 0

            block_size = 512
            start_sample = 30 * block_size
            end_sample = start_sample + 10 * block_size

            if end_sample > len(audio):
                end_sample = len(audio)

            step = max((end_sample - start_sample) // 10, block_size)

            for i in range(start_sample, end_sample - 2048, step):
                segment = audio[i:i + 4096] if i + 4096 <= len(audio) else audio[i:]
                frame = {'audio': segment.tolist(), 'frame_id': i}
                features = extractor.process(frame)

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
            pitch = features.get('pitch', 0.0) if 'features' in locals() else 0.0
            pitch_error = abs(pitch - expected_freq) if expected_freq > 0 else 999.0

            is_good = (most_common_note == expected_note or pitch_error < 15.0) and final_conf >= 0.50

            status = "[GOOD]" if is_good else "[weak]"
            if is_good:
                good_count += 1
            total += 1

            results.append(
                f"{count}-{filename:14} | exp {expected_note:4} ({expected_freq:5.1f} Hz) "
                f"→ det {most_common_note:6} (conf={final_conf:.2f}) {status}"
            )

        except Exception as e:
            results.append(f"{filename:14} | ERROR: {str(e)[:60]}")
    
    print("\n".join(results))
    
    print("\n" + "="*95)
    print(f"Summary: {good_count}/{total} notes detected accurately")
    print(f"Success rate: {100 * good_count / total:.1f}%")
    print(f"\nUsing frames {start_sample/block_size} - {end_sample/block_size}  majority vote — after transient.")

if __name__ == "__main__":
    test_guitar_notes()
