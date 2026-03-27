class Backing:
    def __init__(self):
        pass

    def generate(self, state: str, estimation_state: dict | None = None):
        """Generate or sync backing track based on system state."""
        if state == 'Playing':
            phase_err = estimation_state.get('phase_error', 0.0) if estimation_state else 0.0
            tempo = estimation_state.get('tempo', 120.0) if estimation_state else 120.0
            confidence = estimation_state.get('confidence', 0.0) if estimation_state else 0.0

            print(f"  → BACKING ACTIVE | phase_err={phase_err:+.3f} | "
                  f"tempo={tempo:.1f} | conf={confidence:.3f}")
        elif state in ('Locked', 'Candidate'):
            print(f"  → Pre-loading backing for potential match... (conf={estimation_state.get('confidence', 0.0):.3f})")
        else:
            print(f"  → Backing idle ({state})")