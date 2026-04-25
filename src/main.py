import yaml
import os
import time
import sounddevice as sd

from audio_io import AudioIO
from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing
from thic_midi import THICMIDI   # ← new

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def main():
    print("Podophile + THIC MIDI Integration\n")
    # Find JackTrip input
    jacktrip_device = None
    for i, dev in enumerate(sd.query_devices()):
        if "jacktrip" in dev['name'].lower() or "jackrouter" in dev['name'].lower():
            jacktrip_device = i
            print(f"✅ Using JackTrip audio input: {dev['name']}")
            break

    config = load_config()
    audio_io = AudioIO(config)

    if jacktrip_device is not None:
        audio_io.device = jacktrip_device   # override

    audio_io = AudioIO(config)
    audio_io.device = 8
#    print(f"🎤 Forcing audio input device: {audio_io.device} (JackTrip)")
    feature_extractor = FeatureExtractor(config)
    recognition = Recognition()
    estimation = Estimation(config)
    thic_config = config.get("thic_midi", {}).copy()
    thic_config.pop("bypass_state_machine", None)   # remove key not used by THICMIDI

    thic_midi = THICMIDI(**thic_config)
    
    state_machine = StateMachine(config=config, thic_midi=thic_midi)
    backing = Backing(config)

    last_process_time = time.time()
    target_block_duration = config.get("audio_io", {}).get("block_size", 512) / config.get("audio_io", {}).get("sample_rate", 44100)

    try:
        audio_io.start()
        print("🎸 Listening... Play your guitar! (THIC should react)\n")

        while True:
            current_time = time.time()
            elapsed = current_time - last_process_time

            if elapsed >= target_block_duration * 0.9:
                audio_frame = audio_io.read()
                features = feature_extractor.process(audio_frame)
                features = feature_extractor.process(audio_frame)
                
                # === QUICK RMS DEBUG ===
  #              print(f"RMS: {features.get('rms', 0):.5f} | Pitch: {features.get('pitch', 0):.1f} Hz | Conf: {features.get('pitch_confidence', 0):.3f}")
                
                rec_result = recognition.recognize(features)
                rec_result = recognition.recognize(features)

                # Pass pitch through estimation
                est_state = estimation.update(features)
                est_state['pitch'] = features.get('pitch', 0.0)   # crucial for THIC

                current_state = state_machine.transition(est_state)
                backing.generate(current_state, est_state)

                last_process_time = current_time

            time.sleep(0.001)

    except KeyboardInterrupt:
        print("\n\nStopping Podophile + THIC...")
    finally:
        state_machine.close()
        audio_io.stop()

if __name__ == "__main__":
    main()