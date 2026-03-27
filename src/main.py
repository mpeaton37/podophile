from audio_io import AudioIO
from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing
import time

def main():
    print("Podophile Prototype - Real Audio Mode\n")

    # Use device=0 for Scarlett 2i4, or None for system default
    audio_io = AudioIO(sample_rate=44100, block_size=512, device=0)   # Change to 0 for Scarlett

    feature_extractor = FeatureExtractor()
    recognition = Recognition()
    estimation = Estimation(use_stateest=True, simulate=False)
    state_machine = StateMachine()
    backing = Backing()

    try:
        audio_io.start()
        print("Listening... Play your guitar! (Ctrl+C to stop)\n")

        while True:
            audio_frame = audio_io.read()
            features = feature_extractor.process(audio_frame)
            rec_result = recognition.recognize(features)

            est_state = estimation.update(rec_result, features)
            current_state = state_machine.transition(est_state)

            backing.generate(current_state, est_state)

            # Small sleep to prevent 100% CPU usage during testing
            time.sleep(0.005)

    except KeyboardInterrupt:
        print("\n\nStopping Podophile...")
    finally:
        audio_io.stop()

if __name__ == "__main__":
    main()