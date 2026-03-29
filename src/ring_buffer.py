import numpy as np
from collections import deque
import threading

class RingBuffer:
    """Thread-safe ring buffer for audio blocks."""
    def __init__(self, max_size: int = 32):
        self.buffer = deque(maxlen=max_size)
        self.lock = threading.Lock()

    def write(self, audio_block: np.ndarray):
        with self.lock:
            self.buffer.append(audio_block.copy())

    def read_last_n(self, n: int = 2) -> np.ndarray | None:
        """Read the last N blocks and concatenate them."""
        with self.lock:
            if len(self.buffer) < n:
                return None
            blocks = list(self.buffer)[-n:]
            return np.concatenate(blocks)
