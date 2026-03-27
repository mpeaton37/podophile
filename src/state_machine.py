class StateMachine:
    """
    Podophile State Machine - designed for musical stability
    """
    def __init__(self):
        self.state = 'Idle'
        self.frame_count = 0

        # Thresholds - tuned to be more forgiving but stable
        self.confidence_threshold = 0.65
        self.hysteresis_low = 0.50
        self.stability_threshold = 0.55
        self.min_candidate_frames = 8      # require more consistency

        self.candidate_frames = 0
        self.playing_frames = 0

    def transition(self, estimation_state: dict) -> str:
        self.frame_count += 1
        conf = estimation_state.get('confidence', 0.0)
        stab = estimation_state.get('stability', 0.0)
        phase_err = estimation_state.get('phase_error', 0.0)
        tempo = estimation_state.get('tempo', 120.0)

        prev_state = self.state

        if self.state == 'Idle':
            self.state = 'Armed'

        elif self.state == 'Armed':
            if conf > 0.45:
                self.state = 'Candidate'
                self.candidate_frames = 1

        elif self.state == 'Candidate':
            self.candidate_frames += 1

            if (conf >= self.confidence_threshold and 
                stab >= self.stability_threshold and 
                self.candidate_frames >= self.min_candidate_frames):
                self.state = 'Locked'
            elif conf < 0.40:
                self.state = 'Armed'
                self.candidate_frames = 0

        elif self.state in ('Locked', 'Playing'):
            if conf > self.hysteresis_low and stab > 0.45:
                self.state = 'Playing'
                self.playing_frames += 1
            else:
                self.state = 'Recovery'

        elif self.state == 'Recovery':
            if conf > self.confidence_threshold and stab > self.stability_threshold:
                self.state = 'Playing'
            elif conf < 0.38:
                self.state = 'Armed'
                self.candidate_frames = 0

        if self.state != prev_state:
            print(f"[{self.frame_count:3d}] {prev_state:10} → {self.state:10} "
                  f"conf={conf:.3f} stab={stab:.3f} phase_err={phase_err:+.3f} tempo={tempo:.1f}")

        return self.state