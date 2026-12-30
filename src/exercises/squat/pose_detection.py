"""Single-leg calibration, tracking and feedback for squats."""
from ...common.config import LOG_DIRECTORY, PROJECT_ROOT
from ...common.workout import Reading, run_workout
from ...common.landmarks import LEGS, pixel_point
from .angle_calculation import calculate_angle
from .angle_smoothing import AngleSmoother
from .calibration import SquatCalibration
from .rep_counter import SquatCounter
from .squat_depth import check_squat_depth
from .squat_feedback import get_squat_feedback
from .squat_states import detect_squat_state


class SquatSession:
    """Keep calibration, tracking, and rep state separate from camera I/O."""

    def __init__(self, completed_reps=0):
        self.counter = SquatCounter()
        self.counter.rep_count = completed_reps
        self.smoother = AngleSmoother(window_size=5)
        self.calibration = SquatCalibration()
        self.phase = "STANDING"
        self.visible_seconds = 0.0
        self.previous_sample = None
        self.calibration_side = None
        self.thresholds = None
        self.error = None
        self.angle = None
        self.minimum = None
        self.completed_minimum = None

    def interrupt(self):
        # Keep the calibration and completed reps, never a half-finished movement.
        self.previous_sample = None
        self.angle = self.minimum = None
        self.smoother.reset()
        self.counter.reset_pending_rep()

    def observe(self, landmarks, frame_shape, elapsed):
        count = self.counter.rep_count
        feedback = self.update(landmarks, frame_shape, elapsed)
        metrics = None
        if self.angle is None:
            phase = "Find leg"
        elif self.thresholds is None:
            phase = "Retry" if self.error else "Calibrate"
        else:
            phase = self.counter.state.replace("_", " ").title()
            if self.counter.rep_count > count:
                metrics = {"minimum_knee_angle": round(self.completed_minimum, 1),
                           "depth_threshold": self.thresholds["depth_threshold"]}
        return Reading(self.counter.rep_count, self.calibration_side if self.angle is not None else None,
                       self.angle, phase, feedback, metrics)

    def update(self, landmarks, frame_shape, now):
        height, width = frame_shape[:2]
        legs = {}
        for side, indices in LEGS.items():
            points = [pixel_point(landmarks, i, width, height) for i in indices]
            angle = calculate_angle(*points)
            if angle is not None:
                legs[side] = angle, min(landmarks[i].visibility for i in indices)

        side = self.calibration_side
        if side not in legs:
            self.interrupt()
            if self.thresholds is not None:
                return "Show the calibrated leg again, or press R to switch sides."
            if not legs:
                return "Show a full hip, knee and ankle from the side."
            side = max(legs, key=lambda item: legs[item][1])
            if side != self.calibration_side:
                self.calibration = SquatCalibration()
                self.phase, self.visible_seconds = "STANDING", 0.0
                self.calibration_side = side
        angle = self.angle = self.smoother.update(legs[side][0])

        if self.thresholds is None:
            if self.error:
                return f"{self.error} Press R to retry."
            if self.previous_sample is not None:
                # A stall cannot finish calibration while no samples arrive.
                self.visible_seconds += min(0.25, max(0.0, now - self.previous_sample))
            self.previous_sample = now
            if self.phase == "STANDING":
                if self.visible_seconds < 3:
                    self.calibration.add_standing_angle(angle)
                    return f"Stand upright: {3 - int(self.visible_seconds)}s"
                self.phase, self.visible_seconds = "SQUAT", 0.0
                self.smoother.reset()
                return "Perform slow squats for 8 seconds."
            if self.visible_seconds < 8:
                self.calibration.add_squat_angle(angle)
                return f"Perform slow squats: {8 - int(self.visible_seconds)}s"
            try:
                self.thresholds = self.calibration.calculate_thresholds()
            except ValueError as error:
                self.error = str(error)
                return f"{self.error} Press R to retry."
            return "Calibration complete. Stand up to start counting."

        standing = self.thresholds["standing_threshold"]
        bottom = self.thresholds["bottom_threshold"]
        depth = self.thresholds["depth_threshold"]
        squat_state = detect_squat_state(angle, standing, bottom)
        depth_status = check_squat_depth(angle, standing, depth, max(0, depth - 20))
        before = self.counter.rep_count
        self.counter.update(squat_state, depth_status == "TARGET DEPTH REACHED")
        if self.counter.rep_count > before:
            self.completed_minimum = self.minimum
        if self.counter.state in ("STANDING", "WAITING"):
            self.minimum = None
        else:
            self.minimum = angle if self.minimum is None else min(self.minimum, angle)
        if self.counter.state == "WAITING":
            return "Stand upright to begin the next rep."
        if self.counter.state == "GOING_UP" and self.counter.reached_target_depth:
            return "Target reached. Return to standing."
        return get_squat_feedback(depth_status)


def run_squat(camera_index=0, *, record=False, recording_directory=PROJECT_ROOT / "recordings",
              log_directory=LOG_DIRECTORY, goal=0):
    return run_workout("squat", SquatSession, camera_index, record=record, recording_directory=recording_directory,
                       log_directory=log_directory, goal=goal)


if __name__ == "__main__":
    run_squat()
