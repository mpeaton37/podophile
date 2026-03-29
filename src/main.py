import yaml
import os

from audio_io import AudioIO
from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing
import time
from logger import setup_logger

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def main():
    logger = setup_logger("main")
    logger.info("Podophile Prototype - Real Audio Mode with Rate Control\n")

    config = load_config()

    audio_io = AudioIO(config)
    feature_extractor = FeatureExtractor(config)
    recognition = Recognition()
    estimation = Estimation(config)
    state_machine = StateMachine(config)
    backing = Backing(config)

    last_process_time = time.time()
    target_block_duration = config.get("audio_io", {}).get("block_size", 512) / config.get("audio_io", {}).get("sample_rate", 44100)

    try:
        audio_io.start()
        logger.info("Listening... Play your guitar! (Ctrl+C to stop)\n")

        while True:
            current_time = time.time()
            elapsed = current_time - last_process_time

            # Only process when enough time has passed for the next audio block
            if elapsed >= target_block_duration * 0.9:   # 90% of block time
                audio_frame = audio_io.read()
                features = feature_extractor.process(audio_frame)
                rec_result = recognition.recognize(features)

                est_state = estimation.update(features)
                current_state = state_machine.transition(est_state)

                backing.generate(current_state, est_state)

                last_process_time = current_time

            # Small sleep to prevent 100% CPU
            time.sleep(0.001)

    except KeyboardInterrupt:
        logger.info("\n\nStopping Podophile...")
    finally:
        audio_io.stop()

if __name__ == "__main__":
    main()
