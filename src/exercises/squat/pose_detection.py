"""Calibrated squat webcam demo, with optional local recording."""
import time
from datetime import datetime
from pathlib import Path

import cv2

from ...common.config import PROJECT_ROOT
from ...common.camera import open_camera, read_frame, release_camera, show_frame
from ...common.drawing import draw_pose, draw_status
from ...common.landmarks import LEGS, pixel_point
from ...common.pose_tracker import PoseTracker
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
            self.previous_sample = None
            self.smoother.reset()
            self.counter.reset_pending_rep()
            if self.thresholds is not None:
                return "Show the calibrated leg again, or press R to switch sides."
            if not legs:
                return "Show a full hip, knee and ankle from the side."
            side = max(legs, key=lambda item: legs[item][1])
            if side != self.calibration_side:
                self.calibration = SquatCalibration()
                self.phase, self.visible_seconds = "STANDING", 0.0
                self.calibration_side = side
        angle = self.smoother.update(legs[side][0])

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
        self.counter.update(squat_state, depth_status == "TARGET DEPTH REACHED")
        return f"{side.title()} knee: {angle:.0f} deg | {get_squat_feedback(depth_status)}"


def run_squat(camera_index=0, *, record=False, recording_directory=PROJECT_ROOT / "recordings"):
    camera = open_camera(camera_index)
    writer = None
    recording_path = None
    recording_size = None
    window_used = False
    try:
        session = SquatSession()
        with PoseTracker() as tracker:
            while True:
                frame = read_frame(camera)
                landmarks = tracker.detect(frame)
                feedback = session.update(landmarks, frame.shape, time.monotonic())
                draw_pose(frame, landmarks)
                draw_status(frame, (f"Squat | Reps: {session.counter.rep_count}", feedback,
                                    "R: recalibrate   Q: quit" + ("   [REC]" if record else "")))
                if record:
                    if writer is None:
                        target = Path(recording_directory)
                        target.mkdir(parents=True, exist_ok=True)
                        filename = datetime.now().strftime("squat_session_%Y%m%d_%H%M%S_%f.mp4")
                        candidate = target / filename
                        fps = camera.get(cv2.CAP_PROP_FPS)
                        recording_size = (frame.shape[1], frame.shape[0])
                        writer = cv2.VideoWriter(str(candidate), cv2.VideoWriter_fourcc(*"mp4v"),
                                                 fps if 1 <= fps <= 240 else 20.0, recording_size)
                        if not writer.isOpened():
                            raise RuntimeError("Could not start MP4 recording. Try without --record.")
                        recording_path = candidate
                    output_frame = (frame if (frame.shape[1], frame.shape[0]) == recording_size
                                    else cv2.resize(frame, recording_size))
                    writer.write(output_frame)
                window_used = True
                key = show_frame("FitVision AI - Squat Detection", frame)
                if key in (ord("q"), 27):
                    break
                if key == ord("r"):
                    session = SquatSession(completed_reps=session.counter.rep_count)
    finally:
        try:
            if writer is not None:
                writer.release()
        finally:
            release_camera(camera, window_used=window_used)
    if recording_path:
        print(f"Video saved: {recording_path}")


if __name__ == "__main__":
    run_squat()
