import numpy as np
import librosa
from typing import Dict, Any

class FeatureExtractor:
    """
    Improved feature extraction with better low-range pitch detection and smoothing.
    Uses overlapped 1024-sample windows from the ring buffer.
    """
    def __init__(self, sample_rate: int = 44100):
        self.sample_rate = sample_rate
        self.frame_count = 0

        # Guitar range
        self.fmin = 70.0      # Low E2
        self.fmax = 1600.0    # High E6 with headroom

        # Simple pitch smoothing (exponential moving average)
        self.smoothed_pitch = 0.0
        self.pitch_alpha = 0.7   # smoothing factor

    def process(self, audio_frame: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        frame_id = audio_frame['frame_id']

        # Get audio (should be 1024 samples from last 2 blocks)
        audio = np.array(audio_frame['audio'], dtype=np.float32)

        # Ensure exactly 1024 samples
        if len(audio) < 1024:
            audio = np.pad(audio, (0, 1024 - len(audio)), mode='constant')
        elif len(audio) > 1024:
            audio = audio[-1024:]

        rms = float(np.sqrt(np.mean(audio ** 2)))
        peak = float(np.max(np.abs(audio)))

        # Onset strength
        onset_env = librosa.onset.onset_strength(
            y=audio,
            sr=self.sample_rate,
            hop_length=256,
            n_fft=1024
        )
        onset_strength = float(np.mean(onset_env)) if len(onset_env) > 0 else 0.0

        # Pitch detection - tuned for full guitar range
        try:
            f0 = librosa.yin(
                audio,
                fmin=self.fmin,
                fmax=self.fmax,
                sr=self.sample_rate,
                frame_length=1024,
                hop_length=256,
                trough_threshold=0.1
            )

            valid_f0 = f0[f0 > 0]
            raw_pitch = float(np.median(valid_f0)) if len(valid_f0) > 0 else 0.0

            # Simple exponential smoothing on pitch to reduce jitter
            if raw_pitch > 70:
                if self.smoothed_pitch == 0.0:
                    self.smoothed_pitch = raw_pitch
                else:
                    self.smoothed_pitch = self.pitch_alpha * self.smoothed_pitch + (1 - self.pitch_alpha) * raw_pitch
                pitch = self.smoothed_pitch
            else:
                pitch = 0.0

            pitch_confidence = 0.78 if pitch > 70 else 0.0

        except Exception:
            pitch = 0.0
            pitch_confidence = 0.0

        # Debug output every 10 frames
        if self.frame_count % 10 == 0:
            print(f"DEBUG Feature [{frame_id}] pitch={pitch:.1f}Hz  onset={onset_strength:.3f}  rms={rms:.3f}  confidence={pitch_confidence:.2f}")

        return {
            'frame_id': frame_id,
            'pitch': pitch,
            'pitch_confidence': pitch_confidence,
            'onset_strength': onset_strength,
            'rms': rms,
            'peak': peak,
            'chroma': [0.1] * 12,
        }