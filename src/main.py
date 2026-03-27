from audio_io import AudioIO
from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing
import time
import sys

def main():
    print("Podophile Prototype - Real Audio Mode with Persistent Header\n")

    audio_io = AudioIO(sample_rate=44100, block_size=2048, device=0)
    feature_extractor = FeatureExtractor()
    recognition = Recognition()
    estimation = Estimation(use_stateest=True, simulate=False)
    state_machine = StateMachine()
    backing = Backing()

    try:
        audio_io.start()
        print("🎸 Play your guitar! (Ctrl+C to stop)\n")

        # Persistent header

        while True:
            audio_frame = audio_io.read()
            features = feature_extractor.process(audio_frame)
            rec_result = recognition.recognize(features)

            est_state = estimation.update(rec_result, features)
            current_state = state_machine.transition(est_state)

            backing.generate(current_state, est_state)

            # Live updating line (overwrites itself)
            print("Frame | RMS    | Onset  | Pitch   | Conf   | State      | PhaseErr")
            print("-" * 72)
            print(f"{est_state['frame_count']:5d} | "
                  f"{features.get('rms', 0):.4f} | "
                  f"{features.get('onset_strength', 0):.3f} | "
                  f"{features.get('pitch', 0):7.1f} | "
                  f"{est_state['confidence']:.3f} | "
                  f"{current_state:10} | "
                  f"{est_state['phase_error']:+.3f}", end="\r")

            time.sleep(0.005)

    except KeyboardInterrupt:
        print("\n\nStopping Podophile...")
    finally:
        audio_io.stop()

if __name__ == "__main__":
    main()