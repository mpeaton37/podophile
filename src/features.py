class FeatureExtractor:
    def __init__(self):
        pass

    def process(self, audio_frame):
        frame_id = audio_frame['frame_id']
        # Dummy features: cycling pitch, varying confidence, periodic onsets
        pitch = 440.0 + (frame_id % 50) * 2.0
        pitch_confidence = 0.7 + 0.2 * ((frame_id % 20) / 20.0)
        onset_strength = 0.8 if (frame_id % 25) == 0 else 0.1
        chroma = [0.05 + 0.1 * ((frame_id + i) % 12 == 0) for i in range(12)]
        return {
            'frame_id': frame_id,
            'pitch': pitch,
            'pitch_confidence': pitch_confidence,
            'onset_strength': onset_strength,
            'chroma': chroma
        }
