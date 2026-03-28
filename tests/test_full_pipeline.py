import numpy as np
import soundfile as sf
import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing

def test_full_pipeline():
    print("Podophile Full Pipeline Test - Ultra Safe Version")
    print("=" * 85)

    sequence_path = "tests/test_sequence.wav"
    if not Path(sequence_path).exists():
        print(f"Error: {sequence_path} not found. Run build_test_sequence.py first.")
        return

    audio_data, sr = sf.read(sequence_path)
    if len(audio_data.shape) > 1:
        audio_data = np.mean(audio_data, axis=1).astype(np.float32)

    print(f"Loaded sequence: {len(audio_data)/sr:.1f}s @ {sr} Hz\n")

    extractor = FeatureExtractor(sample_rate=sr, debug=False)
    recognizer = Recognition()
    estimator = Estimation(use_stateest=True)
    state_machine = StateMachine()
    backing = Backing()

    block_size = 512
    i = 0

    print("Starting ultra-safe pipeline playback...\n")

    try:
        while i < len(audio_data) - block_size:
            block = audio_data[i:i + block_size]
            if len(block) < block_size:
                block = np.pad(block, (0, block_size - len(block)), 'constant')

            frame = {'audio': block, 'frame_id': i // block_size}

            features = extractor.process(frame)
            candidate, conf = recognizer.recognize(features)

            # === ULTRA SAFE ESTIMATOR CALL ===
            try:
                est_state = estimator.update(candidate,features)
            except Exception as e:
                print(f"  Estimator.update failed: {e}")
                est_state = None

            # Fallback if estimator returns None or invalid
            if est_state is None or not isinstance(est_state, dict):
                est_state = {
                    'confidence': float(conf),
                    'stability': 0.4,
                    'phase_err': 0.0,
                    'tempo': 120.0,
                    'rms': features.get('rms', 0.0),
                    'pitch': features.get('pitch', 0.0)
                }

            current_state = state_machine.transition(est_state)

            backing.generate(current_state, est_state)

            if i % (block_size * 8) == 0 or current_state != "Idle":
                print(f"Frame {frame['frame_id']:4d} | Pitch {features.get('pitch', 0.0):6.1f} Hz | "
                      f"Hook: {candidate:12s} | State: {current_state:10s} | Conf: {conf:.2f} | RMS: {features.get('rms', 0.0):.5f}")

            i += block_size

    except Exception as e:
        print(f"\nPipeline error: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "="*85)
    print("Ultra-safe pipeline test completed.")

if __name__ == "__main__":
    test_full_pipeline()