class Estimation:
    def __init__(self):
        self.state = {
            'position': 0,
            'confidence': 0.0
        }

    def update(self, recognition_result):
        # Update state based on recognition confidence
        self.state['position'] += 1
        self.state['confidence'] = recognition_result['confidence']
        return self.state
