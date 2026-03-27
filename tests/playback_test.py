import soundfile as sf
import numpy as np
import time
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing

def playback_test():
    print("Podophile Playback Test - Direct Numpy Fix")
    print("Using recorded file: tests/test_guitar.wav\n")

    audio_data, sample_rate = sf.read("tests/test_guitar.wav")
    if audio_data.ndim > 1:
        audio_data = np.mean(audio_data, axis=1).astype(np.float32)

    print(f"Loaded {len(audio_data)/sample_rate:.1f}s @ {sample_rate} Hz | Max amplitude: {np.max(np.abs(audio_data)):.4f}\n")

    feature_extractor = FeatureExtractor(sample_rate=sample_rate)
    recognition = Recognition()
    estimation = Estimation(use_stateest=True, fps=100.0, simulate=False)
    state_machine = StateMachine()
    backing = Backing()

    block_size = 512
    i = 0

    try:
        while i < len(audio_data):
            end = min(i + block_size, len(audio_data))
            block = audio_data[i:end]

            if len(block) < block_size:
                block = np.pad(block, (0, block_size - len(block)), 'constant')

            # Pass numpy array directly - no .tolist()
            audio_frame = {
                'audio': block,                    # numpy array
                'frame_id': i // block_size,
                'sample_rate': sample_rate,
                'block_size': block_size,
            }

            features = feature_extractor.process(audio_frame)
            rec_result = recognition.recognize(features)

            est_state = estimation.update(rec_result, features)
            current_state = state_machine.transition(est_state)

            backing.generate(current_state, est_state)

            i += block_size
            time.sleep(0.008)

    except KeyboardInterrupt:
        print("\nStopped by user.")
    except Exception as e:
        print(f"Error during playback: {e}")

    print("\nPlayback test finished.")

if __name__ == "__main__":
    playback_test()