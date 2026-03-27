import numpy as np
import librosa
from typing import Dict, Any

class FeatureExtractor:
    """
    Uses overlapped 1024-sample windows - the same strategy that worked in test_pitch.py.
    """
    def __init__(self, sample_rate: int = 44100):
        self.sample_rate = sample_rate
        self.frame_count = 0
        self.last_block = None

        self.fmin = 75.0
        self.fmax = 1600.0

        self.smoothed_pitch = 0.0
        self.pitch_alpha = 0.5
        self.pitch_history = []

    def process(self, audio_frame: Dict[str, Any]) -> Dict[str, Any]:
        self.frame_count += 1
        frame_id = audio_frame['frame_id']

        # Get current 512-sample block
        current = audio_frame['audio']
        if not isinstance(current, np.ndarray):
            current = np.array(current, dtype=np.float32)
        else:
            current = current.astype(np.float32)

        # Build overlapped 1024-sample window
        if self.last_block is None:
            audio = current
        else:
            audio = np.concatenate([self.last_block, current])

        # Keep last 1024 samples
        if len(audio) > 1024:
            audio = audio[-1024:]
        elif len(audio) < 1024:
            audio = np.pad(audio, (0, 1024 - len(audio)), 'constant')

        # Save current block for next frame
        self.last_block = current[-min(512, len(current)) : ]

        rms = float(np.sqrt(np.mean(audio ** 2)))
        peak = float(np.max(np.abs(audio)))

        # Onset strength
        onset_env = librosa.onset.onset_strength(
            y=audio, sr=self.sample_rate, hop_length=256, n_fft=1024
        )
        onset_strength = float(np.mean(onset_env)) if len(onset_env) > 0 else 0.0

        # Pitch detection
        raw_pitch = 0.0
        yin_f0 = None
        try:
            # Debug: print audio window stats
            if self.frame_count <= 16 or self.frame_count % 8 == 0:
                print(f"DEBUG [{frame_id}] audio window: dtype={audio.dtype}, shape={audio.shape}, min={audio.min():.5f}, max={audio.max():.5f}, mean={audio.mean():.5f}")
                print(f"DEBUG [{frame_id}] first 10 samples: {audio[:10]}")
            f0 = librosa.yin(
                audio,
                fmin=self.fmin,
                fmax=self.fmax,
                sr=self.sample_rate,
                frame_length=1024,
                hop_length=256,
                trough_threshold=0.1
            )
            yin_f0 = f0
            valid_f0 = f0[f0 > 20]
            raw_pitch = float(np.median(valid_f0)) if len(valid_f0) > 0 else 0.0

            # Debug: print yin output
            if self.frame_count <= 16 or self.frame_count % 8 == 0:
                print(f"DEBUG [{frame_id}] librosa.yin output: {f0}")
                print(f"DEBUG [{frame_id}] valid_f0: {valid_f0}")

        except Exception as e:
            print(f"YIN error on frame {frame_id}: {e}")

        # Strong smoothing
        if 75 < raw_pitch < 1600:
            if self.smoothed_pitch == 0.0:
                self.smoothed_pitch = raw_pitch
            else:
                self.smoothed_pitch = self.pitch_alpha * self.smoothed_pitch + (1 - self.pitch_alpha) * raw_pitch

            self.pitch_history.append(self.smoothed_pitch)
            if len(self.pitch_history) > 8:
                self.pitch_history.pop(0)
            pitch = float(np.median(self.pitch_history))
        else:
            pitch = 0.0
            if self.pitch_history:
                self.pitch_history.pop(0)

        pitch_confidence = 0.82 if pitch > 80 else 0.0

        if self.frame_count % 8 == 0 or self.frame_count <= 16:
            print(f"DEBUG Feature [{frame_id}] raw={raw_pitch:.1f}Hz → smoothed={pitch:.1f}Hz  onset={onset_strength:.3f} rms={rms:.5f} conf={pitch_confidence:.2f}")

        return {
            'frame_id': frame_id,
            'pitch': pitch,
            'pitch_confidence': pitch_confidence,
            'onset_strength': onset_strength,
            'rms': rms,
            'peak': peak,
            'chroma': [0.1] * 12,
        }
