import os
import numpy as np
import soundfile as sf
import sys
from collections import Counter

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from features import FeatureExtractor
from recognition import Recognition

def filename_to_expected_note_and_freq(filename: str) -> tuple[str, float]:
    """Corrected mapping for Kaggle guitar single-note dataset."""
    parts = filename.split('_')
    if len(parts) < 2:
        return ("Unknown", 0.0)
    
    string_fret = parts[0] + '_' + parts[1]
    
    note_map = {
        # E6 string (low E)
        'E6_0': ('E2', 82.41), 'E6_1': ('F2', 87.31), 'E6_2': ('F#2', 92.50),
        'E6_3': ('G2', 98.00), 'E6_4': ('G#2', 103.83), 'E6_5': ('A2', 110.00),
        'E6_6': ('A#2', 116.54), 'E6_7': ('B2', 123.47), 'E6_8': ('C3', 130.81),
        'E6_9': ('C#3', 138.59), 'E6_10': ('D3', 146.83), 'E6_11': ('D#3', 155.56),
        'E6_12': ('E3', 164.81),

        # A5 string
        'A5_0': ('A2', 110.00), 'A5_1': ('A#2', 116.54), 'A5_2': ('B2', 123.47),
        'A5_3': ('C3', 130.81), 'A5_4': ('C#3', 138.59), 'A5_5': ('D3', 146.83),
        'A5_6': ('D#3', 155.56), 'A5_7': ('E3', 164.81), 'A5_8': ('F3', 174.61),
        'A5_9': ('F#3', 185.00), 'A5_10': ('G3', 196.00), 'A5_11': ('G#3', 207.65),
        'A5_12': ('A3', 220.00), 'A5_13': ('A#3', 233.08), 'A5_14': ('B3', 246.94),
        'A5_15': ('C4', 261.63), 'A5_16': ('C#4', 277.18), 'A5_17': ('D4', 293.66),
        'A5_18': ('D#4', 311.13),

        # G3 string
        'G3_0': ('G3', 196.00), 'G3_1': ('G#3', 207.65), 'G3_2': ('A3', 220.00),
        'G3_3': ('A#3', 233.08), 'G3_4': ('B3', 246.94), 'G3_5': ('C4', 261.63),
        'G3_6': ('C#4', 277.18), 'G3_7': ('D4', 293.66), 'G3_8': ('D#4', 311.13),
        'G3_9': ('E4', 329.63), 'G3_10': ('F4', 349.23), 'G3_11': ('F#4', 369.99),

        # B2 string
        'B2_0': ('B3', 246.94), 'B2_1': ('C4', 261.63), 'B2_2': ('C#4', 277.18),
        'B2_3': ('D4', 293.66), 'B2_4': ('D#4', 311.13), 'B2_5': ('E4', 329.63),
        'B2_6': ('F4', 349.23), 'B2_7': ('F#4', 369.99), 'B2_8': ('G4', 392.00),
        'B2_9': ('G#4', 415.30), 'B2_10': ('A4', 440.00), 'B2_11': ('A#4', 466.16),
        'B2_12': ('B4', 493.88), 'B2_13': ('C5', 523.25), 'B2_14': ('C#5', 554.37),
        'B2_15': ('D5', 587.33), 'B2_16': ('D#5', 622.25),
    }
    
    if string_fret in note_map:
        return note_map[string_fret]
    
    # Fallbacks
    if parts[0].startswith('E6'): return ('E2', 82.41)
    if parts[0].startswith('A5'): return ('A2', 110.00)
    if parts[0].startswith('G3'): return ('G3', 196.00)
    if parts[0].startswith('B2'): return ('B3', 246.94)
    if parts[0].startswith('E1'): return ('E4', 329.63)
    
    return ("Unknown", 0.0)


def test_guitar_notes():
    print("Podophile Guitar Individual Note Detection Test")
    print("=" * 95)
    
    dataset_dir = "./datasets/guitar/acoustic"
    if not os.path.exists(dataset_dir):
        print(f"❌ Dataset not found at {dataset_dir}")
        return
    
    recognizer = Recognition()
    extractor = FeatureExtractor(sample_rate=44100, debug=False)
    
    files = sorted([f for f in os.listdir(dataset_dir) if f.endswith('.wav')])
    
    good_count = 0
    total = 0
    results = []
    
    print(f"Testing first 80 files...\n")
    
    for filename in files[:80]:
        filepath = os.path.join(dataset_dir, filename)
        
        try:
            audio, sr = sf.read(filepath)
            if audio.ndim > 1:
                audio = np.mean(audio, axis=1).astype(np.float32)
            
            if len(audio) < 512:
                results.append(f"{filename:14} | SKIPPED (too short)")
                continue

            # Take frames 10–20 (after the initial pluck transient has subsided)
            note_votes = []
            conf_sum = 0.0
            conf_count = 0

            # Approximate frame size ~512 samples
            block_size = 512
            start_sample = 20 * block_size          # Start after ~10 blocks
            end_sample = start_sample + 10 * block_size            # Take 10 blocks total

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

            # Majority vote + average confidence
            if note_votes:
                most_common_note = Counter(note_votes).most_common(1)[0][0]
                final_conf = conf_sum / conf_count if conf_count > 0 else 0.0
            else:
                most_common_note = "None"
                final_conf = 0.0

#            print(note_votes)
            expected_note, expected_freq = filename_to_expected_note_and_freq(filename)
            pitch = features.get('pitch', 0.0) if 'features' in locals() else 0.0
            pitch_error = abs(pitch - expected_freq) if expected_freq > 0 else 999.0

            is_good = (most_common_note == expected_note or pitch_error < 15.0) and final_conf >= 0.50

            status = "[GOOD]" if is_good else "[weak]"
            if is_good:
                good_count += 1
            total += 1

            results.append(
                f"{filename:14} | exp {expected_note:4} ({expected_freq:5.1f} Hz) "
                f"→ det {most_common_note:6} (conf={final_conf:.2f}) {status}"
            )

        except Exception as e:
            results.append(f"{filename:14} | ERROR: {str(e)[:60]}")
    
    print("\n".join(results))
    
    print("\n" + "="*95)
    print(f"Summary: {good_count}/{total} notes detected accurately")
    print(f"Success rate: {100 * good_count / total:.1f}%")
    print("\nThis test uses majority vote across multiple frames for robustness.")

if __name__ == "__main__":
    test_guitar_notes()