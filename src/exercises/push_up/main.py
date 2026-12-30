"""Side-view push-up measurements and repetition tracking."""
from ...common.config import LOG_DIRECTORY
from ...common.workout import Reading, run_workout
from .angle import measure_sides
from .counter import PushUpCounter


class PushUpSession:
    def __init__(self):
        self.counter = PushUpCounter()
        self.active_side = None
        self.minimum = None

    def interrupt(self):
        self.counter.update(None, None, None)
        self.active_side = None
        self.minimum = None

    def observe(self, landmarks, frame_shape, elapsed):
        measurements = measure_sides(landmarks, frame_shape)
        if self.active_side not in measurements:
            self.interrupt()
            self.active_side = max(measurements, key=lambda item: measurements[item][-1], default=None)
        side = self.active_side
        if side is None:
            return Reading(self.counter.count, None, None, "Find body", "Show your whole body from the side.")
        elbow, hip, orientation, _ = measurements[side]
        before = self.counter.count
        count, state = self.counter.update(elbow, hip, orientation)
        metrics = None
        if state == "WAITING":
            self.minimum = None
            feedback = "Start at the top with shoulder, hip and ankle in view."
        else:
            self.minimum = min(elbow, self.minimum) if self.minimum is not None else elbow
            if count > before:
                metrics = {"minimum_elbow_angle": round(self.minimum, 1), "return_hip_angle": round(hip, 1)}
                self.minimum = None
            feedback = "Return to the top." if state == "DOWN" else "Top detected. Lower for the next rep."
            if state == "UP" and elbow < self.counter.up_threshold:
                feedback = "Moving down. Waiting for the lower position."
        return Reading(count, side, elbow, state.title(), feedback, metrics)


def main(camera_index=0, *, log_directory=LOG_DIRECTORY, goal=0):
    return run_workout("push-up", PushUpSession, camera_index, goal=goal, log_directory=log_directory)


if __name__ == "__main__":
    main()
