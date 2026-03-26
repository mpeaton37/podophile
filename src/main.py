from audio_io import AudioIO
from features import FeatureExtractor
from recognition import Recognition
from estimation import Estimation
from state_machine import StateMachine
from backing import Backing

def main():
    audio_io = AudioIO()
    feature_extractor = FeatureExtractor()
    recognition = Recognition()
    estimation = Estimation()
    state_machine = StateMachine()
    backing = Backing()

    for _ in range(10):  # Run for 10 iterations
        audio_frame = audio_io.read()
        features = feature_extractor.process(audio_frame)
        recognition_result = recognition.recognize(features)
        estimation_state = estimation.update(recognition_result)
        state_machine.transition(estimation_state)
        backing.generate(state_machine.state)

if __name__ == "__main__":
    main()
