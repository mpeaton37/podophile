class StateMachine:
    def __init__(self):
        self.state = 'Idle'
        self.frame_count = 0
        self.candidate_frames = 0
        self.playing_frames = 0

        # Current locked hook
        self.current_candidate = None

        # Thresholds
        self.confidence_threshold = 0.70
        self.hysteresis_low = 0.52
        self.stability_threshold = 0.60
        self.min_candidate_frames = 8

    def transition(self, estimation_state: dict) -> str:
        self.frame_count += 1
        conf = estimation_state.get('confidence', 0.0)
        stab = estimation_state.get('stability', 0.0)
        candidate = estimation_state.get('candidate', 'unknown')

        prev_state = self.state
        prev_candidate = self.current_candidate

        if self.state == 'Idle':
            self.state = 'Armed'

        elif self.state == 'Armed':
            if conf > 0.45:
                self.state = 'Candidate'
                self.candidate_frames = 1

        elif self.state == 'Candidate':
            self.candidate_frames += 1

            if conf >= self.confidence_threshold and stab >= self.stability_threshold:
                if self.candidate_frames >= self.min_candidate_frames:
                    self.state = 'Locked'
                    self.current_candidate = candidate
            elif conf < 0.42:
                self.state = 'Armed'
                self.candidate_frames = 0

        elif self.state in ('Locked', 'Playing'):
            # Only change candidate if a new high-confidence one appears
            if candidate != self.current_candidate and conf > self.confidence_threshold:
                self.current_candidate = candidate
                print(f"[{self.frame_count:3d}] CANDIDATE CHANGE → {candidate}")

            if conf > self.hysteresis_low and stab > 0.55:
                self.state = 'Playing'
                self.playing_frames += 1
            else:
                self.state = 'Recovery'

        elif self.state == 'Recovery':
            if conf > self.confidence_threshold and stab > self.stability_threshold:
                self.state = 'Playing'
            elif conf < 0.45:
                self.state = 'Armed'
                self.candidate_frames = 0
                self.current_candidate = None

        if self.state != prev_state or candidate != prev_candidate:
            print(f"[{self.frame_count:3d}] {prev_state:10} → {self.state:10} "
                  f"conf={conf:.3f} stab={stab:.3f} candidate={candidate}")

        return self.state