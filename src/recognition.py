import numpy as np

class Recognition:
    def __init__(self):
        self.hook_library = ['dummy_hook', 'riff1', 'verse_hook']
        self.frame_count = 0

    def recognize(self, features: dict) -> dict:
        self.frame_count += 1
        frame_id = features['frame_id']

        # Simulate realistic recognition behavior
        base_conf = 0.65
        # Strong matches on "beats"
        if frame_id % 8 == 0:
            conf = base_conf + 0.28 + 0.05 * np.random.rand()
            candidate = 'dummy_hook'
        # Occasional weak/confused matches
        elif frame_id % 7 == 0:
            conf = base_conf - 0.35
            candidate = 'weak_match'
        else:
            conf = base_conf + 0.08 * np.sin(frame_id * 0.1)
            candidate = 'dummy_hook'

        conf = np.clip(conf, 0.25, 0.96)

        return {
            'frame_id': frame_id,
            'candidate': candidate,
            'confidence': float(conf),
            'rank': 1
        }