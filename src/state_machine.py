import yaml
import os
from logger import setup_logger

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

class StateMachine:
    def __init__(self, config=None):
        self.logger = setup_logger("state_machine")
        if config is None:
            config = load_config()
        sm_cfg = config.get("state_machine", {})
        self.state = 'Idle'
        self.frame_count = 0
        self.candidate_frames = 0
        self.playing_frames = 0
        self.current_candidate = None

        self.confidence_threshold = sm_cfg.get("confidence_threshold", 0.65)
        self.hysteresis_low = sm_cfg.get("hysteresis_low", 0.48)
        self.stability_threshold = sm_cfg.get("stability_threshold", 0.55)
        self.min_candidate_frames = sm_cfg.get("min_candidate_frames", 6)
        self.min_rms = sm_cfg.get("min_rms", 0.008)

    def transition(self, estimation_state: dict) -> str:
        self.frame_count += 1
        conf = estimation_state.get('confidence', 0.0)
        stab = estimation_state.get('stability', 0.0)
        rms = estimation_state.get('rms', 0.0)
        candidate = estimation_state.get('candidate', 'unknown')

        prev_state = self.state
        is_quiet = rms < self.min_rms

        if self.state == 'Idle':
            self.state = 'Armed'

        elif self.state == 'Armed':
            # Allow entry to Candidate if we have decent energy + some confidence or strong onset
            if not is_quiet and (conf > 0.38 or rms > 0.05):
                self.state = 'Candidate'
                self.candidate_frames = 1

        elif self.state == 'Candidate':
            self.candidate_frames += 1

            if not is_quiet and conf >= self.confidence_threshold and stab >= self.stability_threshold:
                if self.candidate_frames >= self.min_candidate_frames:
                    self.state = 'Locked'
                    self.current_candidate = candidate
            elif is_quiet or conf < 0.35:
                self.state = 'Armed'
                self.candidate_frames = 0

        elif self.state in ('Locked', 'Playing'):
            if candidate != self.current_candidate and conf > self.confidence_threshold and not is_quiet:
                self.current_candidate = candidate
                self.logger.info(f"[{self.frame_count:3d}] CANDIDATE CHANGE → {candidate}")

            if not is_quiet and conf > self.hysteresis_low and stab > 0.50:
                self.state = 'Playing'
                self.playing_frames += 1
            else:
                self.state = 'Recovery'

        elif self.state == 'Recovery':
            if not is_quiet and conf > self.confidence_threshold and stab > self.stability_threshold:
                self.state = 'Playing'
            elif is_quiet or conf < 0.40:
                self.state = 'Armed'
                self.candidate_frames = 0
                self.current_candidate = None

        if self.state != prev_state:
            self.logger.info(f"[{self.frame_count:3d}] {prev_state:10} → {self.state:10} "
                  f"conf={conf:.3f} stab={stab:.3f} rms={rms:.5f} candidate={candidate} {'(quiet)' if is_quiet else ''}")

        self.logger.debug(f"StateMachine state: {self.state}, frame={self.frame_count}, conf={conf:.3f}, stab={stab:.3f}, rms={rms:.4f}")
        return self.state
