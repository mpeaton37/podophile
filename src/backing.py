import time
import yaml
import os
from logger import setup_logger

def load_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

class Backing:
    def __init__(self, config=None):
        self.logger = setup_logger("backing")
        if config is None:
            config = load_config()
        backing_cfg = config.get("backing", {})
        self.last_state = None
        self.last_print_time = 0.0
        self.print_interval = backing_cfg.get("print_interval", 0.5)   # seconds between status updates when Playing

    def generate(self, state: str, estimation_state: dict | None = None):
        """Generate or sync backing track based on system state."""
        current_time = time.time()

        if state != self.last_state:
            # Always print on state changes
            if state == 'Playing':
                self.logger.info(f"BACKING STARTED | conf={estimation_state.get('confidence', 0.0):.3f}")
            elif state == 'Locked':
                self.logger.info(f"Locked onto candidate (conf={estimation_state.get('confidence', 0.0):.3f})")
            elif state == 'Candidate':
                self.logger.info(f"Candidate detected (conf={estimation_state.get('confidence', 0.0):.3f})")
            else:
                self.logger.info(f"→ State: {state}")

            self.last_state = state
            self.last_print_time = current_time

        elif state == 'Playing':
            # Print occasional status while playing
            if current_time - self.last_print_time > self.print_interval:
                phase_err = estimation_state.get('phase_error', 0.0)
                tempo = estimation_state.get('tempo', 120.0)
                conf = estimation_state.get('confidence', 0.0)
                
                self.logger.debug(f"BACKING | phase_err={phase_err:+.3f} | tempo={tempo:.1f} | conf={conf:.3f}")
                self.last_print_time = current_time

        elif state in ('Candidate', 'Locked'):
            # Throttle these messages
            if current_time - self.last_print_time > 1.0:
                self.logger.debug(f"Pre-loading backing... (conf={estimation_state.get('confidence', 0.0):.3f})")
                self.last_print_time = current_time
