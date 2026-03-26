class Recognition:
    def __init__(self):
        pass

    def recognize(self, features):
        # Dummy recognition result
        result = {
            'frame_id': features['frame_id'],
            'candidate': 'dummy_hook',
            'confidence': 0.6
        }
        return result
