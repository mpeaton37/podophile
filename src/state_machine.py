class StateMachine:
    def __init__(self):
        self.state = 'Idle'

    def transition(self, estimation_state):
        # Simple state transition logic
        if estimation_state['confidence'] > 0.5:
            self.state = 'Playing'
        else:
            self.state = 'Idle'
        print(f"Current State: {self.state}")
