import numpy as np
import librosa
from typing import Dict, Any

class FeatureExtractor:
    """
    Fast guitar pitch feature extractor using yin.
    Large overlapped windows for stability on low notes.
    """
    def __init__(self, sample_rate: int = 44100, debug: bool = False):
        self.sample_rate = sample_rate
        self.debug = debug

        self.frame_count = 0
        self.last_blocks = []

        self.fmin = 65.0
        self.fmax = 850.0

        self.smoothed_pitch = 0.0
        self.pitch_alpha = 0.70
        self.pitch_history = []

    def process(self, audio_frame: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        frame_id = audio_frame.get('frame_id', 0)

        # Current block
        current = audio_frame['audio']
        if not isinstance(current, np.ndarray):
            current = np.array(current, dtype=np.float32)
        else:
            current = current.astype(np.float32)

        # Large overlapped window
        self.last_blocks.append(current)
        if len(self.last_blocks) > 12:
            self.last_blocks.pop(0)

        audio = np.concatenate(self.last_blocks)
        if len(audio) > 6144:
            audio = audio[-6144:]
        elif len(audio) < 6144:
            audio = np.pad(audio, (0, 6144 - len(audio)), 'constant')

        rms = float(np.sqrt(np.mean(audio ** 2)))

        # Onset
        onset_env = librosa.onset.onset_strength(
            y=audio, sr=self.sample_rate, hop_length=512, n_fft=2048
        )
        onset_strength = float(np.mean(onset_env)) if len(onset_env) > 0 else 0.0

        # YIN pitch detection
        raw_pitch = 0.0
        try:
            f0 = librosa.yin(
                audio,
                fmin=self.fmin,
                fmax=self.fmax,
                sr=self.sample_rate,
                frame_length=2048,
                hop_length=512,
                trough_threshold=0.08
            )
            valid_f0 = f0[(f0 > 65) & (f0 < 850)]
            if len(valid_f0) > 2:
                raw_pitch = float(np.median(valid_f0))

            # Mild anti-octave bias
            if raw_pitch > 0:
                self.pitch_history.append(raw_pitch)
                if len(self.pitch_history) > 10:
                    self.pitch_history.pop(0)
                if len(self.pitch_history) > 4:
                    lowest = np.min(self.pitch_history)
                    if raw_pitch > lowest * 1.65:
                        raw_pitch = lowest

        except Exception:
            pass

        # Smoothing
        if 68 < raw_pitch < 800:
            if self.smoothed_pitch == 0.0:
                self.smoothed_pitch = raw_pitch
            else:
                self.smoothed_pitch = self.pitch_alpha * self.smoothed_pitch + (1 - self.pitch_alpha) * raw_pitch
            pitch = self.smoothed_pitch
        else:
            pitch = 0.0
            if self.pitch_history:
                self.pitch_history.pop(0)

        pitch_confidence = 0.88 if (pitch > 70 and pitch < 450) else 0.40

        return {
            'frame_id': frame_id,
            'pitch': pitch,
            'pitch_confidence': pitch_confidence,
            'onset_strength': onset_strength,
            'rms': rms,
            'peak': float(np.max(np.abs(audio))),
            'chroma': [0.1] * 12,
        }