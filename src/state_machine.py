class StateMachine:
    """
    Podophile State Machine
    Designed for musical stability and low false positives.
    """
    def __init__(self):
        self.state = 'Idle'
        self.frame_count = 0
        self.playing_frames = 0
        self.candidate_frames = 0

        # Thresholds - tuned for musical use
        self.confidence_threshold = 0.68   # Need decent confidence to lock in
        self.hysteresis_low = 0.52         # Once playing, more forgiving
        self.stability_threshold = 0.60

        self.min_candidate_frames = 6      # Require several consistent frames

    def transition(self, estimation_state: dict) -> str:
        self.frame_count += 1
        conf = estimation_state.get('confidence', 0.0)
        stability = estimation_state.get('stability', 0.0)
        prev_state = self.state

        if self.state == 'Idle':
            self.state = 'Armed'   # Auto-arm for prototype

        elif self.state == 'Armed':
            if conf > 0.45:
                self.state = 'Candidate'
                self.candidate_frames = 1

        elif self.state == 'Candidate':
            self.candidate_frames += 1

            if (conf >= self.confidence_threshold and 
                stability >= self.stability_threshold and 
                self.candidate_frames >= self.min_candidate_frames):
                self.state = 'Locked'
            elif conf < 0.40:
                self.state = 'Armed'
                self.candidate_frames = 0

        elif self.state in ('Locked', 'Playing'):
            if conf > self.hysteresis_low and stability > 0.45:
                self.state = 'Playing'
                self.playing_frames += 1
            else:
                self.state = 'Recovery'

        elif self.state == 'Recovery':
            if conf > self.confidence_threshold and stability > self.stability_threshold:
                self.state = 'Playing'
            elif conf < 0.38:
                self.state = 'Armed'
                self.candidate_frames = 0

        # Log meaningful state changes
        if self.state != prev_state:
            print(f"[{self.frame_count:3d}] {prev_state:10} → {self.state:10} "
                  f"conf={conf:.3f} stab={stability:.3f} pos={estimation_state.get('position', 0)}")

        return self.state

    def reset(self):
        """Useful for foot pedal 'stop/clear' later"""
        self.state = 'Idle'
        self.playing_frames = 0
        self.candidate_frames = 0
        print(f"[{self.frame_count}] State machine reset → Idle")
