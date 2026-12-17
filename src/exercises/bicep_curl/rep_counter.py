"""Full-range bicep curl repetition state machine."""
from dataclasses import dataclass

@dataclass(frozen=True)
class RepEvent:
    number: int
    minimum_angle: float

class BicepCurlRepCounter:
    WAITING, READY, CURLING = "WAITING", "READY", "CURLING"
    def __init__(self, extended=150.0, curled=65.0, cooldown=0.35):
        if curled >= extended or cooldown < 0:
            raise ValueError("Require curled < extended and non-negative cooldown")
        self.extended, self.curled, self.cooldown = extended, curled, cooldown
        self.repetitions, self.state = 0, self.WAITING
        self.minimum_angle, self.last_rep_time = 180.0, float("-inf")
    @property
    def is_tracking_rep(self):
        return self.state == self.CURLING
    def update(self, angle, timestamp):
        if angle is None:
            self.reset_pending_rep()
            return None
        angle = float(angle)
        if self.state == self.WAITING:
            if angle >= self.extended:
                self.state = self.READY
        elif self.state == self.READY:
            if angle <= self.curled:
                self.state, self.minimum_angle = self.CURLING, angle
        elif self.state == self.CURLING:
            self.minimum_angle = min(self.minimum_angle, angle)
            if angle >= self.extended:
                self.state = self.READY
                if timestamp-self.last_rep_time >= self.cooldown:
                    self.repetitions += 1
                    self.last_rep_time = timestamp
                    event = RepEvent(self.repetitions, self.minimum_angle)
                    self.minimum_angle = 180.0
                    return event
                self.minimum_angle = 180.0
        return None
    def reset_pending_rep(self):
        self.state, self.minimum_angle = self.WAITING, 180.0

    def reset(self):
        self.repetitions, self.state = 0, self.WAITING
        self.minimum_angle, self.last_rep_time = 180.0, float("-inf")
