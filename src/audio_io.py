class AudioIO:
    def __init__(self, sample_rate=44100, block_size=1024):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.frame_count = 0

    def read(self):
        self.frame_count += 1
        # Dummy audio: zeros
        audio = [0.0] * self.block_size
        return {
            'audio': audio,
            'frame_id': self.frame_count,
            'sample_rate': self.sample_rate,
            'block_size': self.block_size
        }
