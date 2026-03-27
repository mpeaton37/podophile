from audio_io import AudioIO
from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing
import time

def main():
    print("Podophile Prototype - Real Audio Mode with Rate Control\n")

    audio_io = AudioIO(sample_rate=44100, block_size=512, device=0)   # Set to 0 for Scarlett
    feature_extractor = FeatureExtractor()
    recognition = Recognition()
    estimation = Estimation(use_stateest=True, simulate=False)
    state_machine = StateMachine()
    backing = Backing()

    last_process_time = time.time()
    target_block_duration = 512 / 44100.0   # seconds per block

    try:
        audio_io.start()
        print("Listening... Play your guitar! (Ctrl+C to stop)\n")

        while True:
            current_time = time.time()
            elapsed = current_time - last_process_time

            # Only process when enough time has passed for the next audio block
            if elapsed >= target_block_duration * 0.9:   # 90% of block time
                audio_frame = audio_io.read()
                features = feature_extractor.process(audio_frame)
                rec_result = recognition.recognize(features)

                est_state = estimation.update(rec_result, features)
                current_state = state_machine.transition(est_state)

                backing.generate(current_state, est_state)

                last_process_time = current_time

            # Small sleep to prevent 100% CPU
            time.sleep(0.001)

    except KeyboardInterrupt:
        print("\n\nStopping Podophile...")
    finally:
        audio_io.stop()

if __name__ == "__main__":
    main()