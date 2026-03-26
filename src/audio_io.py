class AudioIO:
    def __init__(self, sample_rate=44100, block_size=1024):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.frame_count = 0

    def read(self):
        self.frame_count += 1
        # Dummy audio: sawtooth ramp wave
        audio = [(i - self.block_size // 2) / (self.block_size // 2) * 0.3 for i in range(self.block_size)]
        return {
            'audio': audio,
            'frame_id': self.frame_count,
            'sample_rate': self.sample_rate,
            'block_size': self.block_size
        }
