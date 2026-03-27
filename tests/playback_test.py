import soundfile as sf
import numpy as np
import time
import sys
import os

# Add the src directory to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from audio_io import AudioIO
from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing

def playback_test():
    print("Podophile Playback Test")
    print("Using recorded file: test_guitar.wav\n")

    # Load the recording
    try:
        audio_data, sample_rate = sf.read("tests/test_guitar.wav")   # Go up one level
        if audio_data.ndim > 1:
            audio_data = np.mean(audio_data, axis=1)  # convert to mono if stereo
        print(f"Loaded recording: {len(audio_data)/sample_rate:.1f} seconds @ {sample_rate} Hz")
    except FileNotFoundError:
        print("Error: test_guitar.wav not found in the podophile root directory.")
        print("Please make sure test_guitar.wav is in the podophile/ folder.")
        return
    except Exception as e:
        print(f"Error loading file: {e}")
        return

    # Initialize pipeline
    feature_extractor = FeatureExtractor(sample_rate=sample_rate)
    recognition = Recognition()
    estimation = Estimation(use_stateest=True, fps=100.0, simulate=False)
    state_machine = StateMachine()
    backing = Backing()

    block_size = 512
    print("Starting playback through pipeline...\n")

    try:
        i = 0
        while i < len(audio_data):
            end = min(i + block_size, len(audio_data))
            block = audio_data[i:end]

            if len(block) < block_size:
                block = np.pad(block, (0, block_size - len(block)), mode='constant')

            audio_frame = {
                'audio': block.tolist(),
                'frame_id': i // block_size,
                'sample_rate': sample_rate,
                'block_size': block_size,
                'rms': float(np.sqrt(np.mean(block ** 2))),
                'onset_strength': 0.0
            }

            features = feature_extractor.process(audio_frame)
            rec_result = recognition.recognize(features)

            est_state = estimation.update(rec_result, features)
            current_state = state_machine.transition(est_state)

            backing.generate(current_state, est_state)

            i += block_size
            time.sleep(0.008)   # approximate real-time speed

    except KeyboardInterrupt:
        print("\nPlayback stopped by user.")
    except Exception as e:
        print(f"Error during playback: {e}")

    print("\nPlayback test finished.")

if __name__ == "__main__":
    playback_test()