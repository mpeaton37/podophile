class FeatureExtractor:
    def __init__(self):
        pass

    def process(self, audio_frame):
        frame_id = audio_frame['frame_id']
        # Dummy features
        features = {
            'frame_id': frame_id,
            'pitch': 440.0,
            'pitch_confidence': 0.5,
            'onset_strength': 0.1,
            'chroma': [0.1] * 12
        }
        return features
