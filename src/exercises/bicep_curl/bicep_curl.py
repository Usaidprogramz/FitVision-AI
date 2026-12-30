"""Bicep curl tracking for the desktop session runner."""
from ...common.angle_calculation import ExponentialMovingAverage, angle_from_vertical, calculate_angle
from ...common.config import LOG_DIRECTORY
from ...common.landmarks import pixel_point
from ...common.workout import Reading, run_workout
from .arm_selector import select_visible_arm
from .config import (ANGLE_SMOOTHING_ALPHA, CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT, CURLED_ANGLE,
                     EXTENDED_ANGLE, MIN_VISIBILITY, REP_COOLDOWN_SECONDS)
from .posture_feedback import FormAnalyzer, get_posture_feedback
from .rep_counter import BicepCurlRepCounter


def _midpoint(first, second):
    return ((first[0] + second[0]) / 2.0, (first[1] + second[1]) / 2.0)


class CurlSession:
    def __init__(self):
        self.counter = BicepCurlRepCounter(EXTENDED_ANGLE, CURLED_ANGLE, REP_COOLDOWN_SECONDS)
        self.smoother = ExponentialMovingAverage(ANGLE_SMOOTHING_ALPHA)
        self.analyzer = FormAnalyzer()
        self.active_side = None
        self.last_score = None

    def interrupt(self):
        self.active_side = None
        self.smoother.reset()
        self.counter.reset_pending_rep()
        self.analyzer.reset()

    def observe(self, landmarks, frame_shape, elapsed):
        height, width = frame_shape[:2]
        arm = select_visible_arm(landmarks, width, height, MIN_VISIBILITY, preferred=self.active_side)
        raw = calculate_angle(arm.shoulder, arm.elbow, arm.wrist) if arm else None
        if raw is None:
            self.interrupt()
            return Reading(self.counter.repetitions, None, None, "Find arm",
                           "Show your shoulder, elbow and wrist.", score=self.last_score)
        if arm.side != self.active_side:
            self.interrupt()
            self.active_side = arm.side

        angle = self.smoother.update(raw)
        points = [pixel_point(landmarks, i, width, height, MIN_VISIBILITY) for i in (11, 12, 23, 24)]
        tilt = None
        if all(point is not None for point in points):
            tilt = angle_from_vertical(_midpoint(*points[:2]), _midpoint(*points[2:]))
        feedback = get_posture_feedback(angle, tilt, angle_from_vertical(arm.shoulder, arm.elbow))
        event = self.counter.update(angle, elapsed)
        metrics = None
        if self.counter.is_tracking_rep or event is not None:
            self.analyzer.update(angle, arm.shoulder, arm.elbow, tilt, arm.visibility)
        if event is not None:
            metrics = self.analyzer.finish_rep()
            self.last_score = metrics["total_form_score"]
        elif not self.counter.is_tracking_rep:
            self.analyzer.reset()

        phase = {"WAITING": "Set up", "READY": "Ready", "CURLING": "Return"}[self.counter.state]
        if self.counter.state == self.counter.WAITING:
            feedback = "Start with your arm extended."
        return Reading(self.counter.repetitions, arm.side, angle, phase, feedback, metrics, self.last_score)


def run_bicep_curl(camera_index=CAMERA_INDEX, *, log_directory=LOG_DIRECTORY, goal=0):
    return run_workout("curl", CurlSession, camera_index, goal=goal, log_directory=log_directory,
                       camera_size=(CAMERA_WIDTH, CAMERA_HEIGHT))


if __name__ == "__main__":
    run_bicep_curl()
