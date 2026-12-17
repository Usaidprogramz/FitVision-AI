"""Calibrated squat webcam demo, with optional local recording."""
import time
from datetime import datetime
from pathlib import Path

import cv2

from ...common.config import PROJECT_ROOT
from ...common.drawing import draw_pose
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

    def __init__(self):
        self.counter = SquatCounter()
        self.smoother = AngleSmoother(window_size=5)
        self.calibration = SquatCalibration()
        self.phase = "STANDING"
        self.phase_start = None
        self.side = None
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
        side = self.side if self.side in legs else max(
            legs, key=lambda item: legs[item][1], default=None
        )
        if side != self.side or side is None:
            self.smoother.reset()
            self.counter.reset_pending_rep()
        self.side = side
        if side is None:
            return "Show a full hip, knee and ankle from the side."
        angle = self.smoother.update(legs[side][0])

        if self.thresholds is None:
            if self.error:
                return f"{self.error} Press R to retry."
            if self.phase_start is None:
                self.phase_start = now
            elapsed = now - self.phase_start
            if self.phase == "STANDING":
                if elapsed < 3:
                    self.calibration.add_standing_angle(angle)
                    return f"Stand upright: {3 - int(elapsed)}s"
                self.phase, self.phase_start = "SQUAT", now
                self.smoother.reset()
                return "Perform slow squats for 8 seconds."
            if elapsed < 8:
                self.calibration.add_squat_angle(angle)
                return f"Perform slow squats: {8 - int(elapsed)}s"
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
    camera = cv2.VideoCapture(camera_index)
    writer = None
    recording_path = None
    try:
        if not camera.isOpened():
            raise RuntimeError(f"Could not open camera {camera_index}. Check camera permissions.")
        session = SquatSession()
        with PoseTracker() as tracker:
            while True:
                success, frame = camera.read()
                if not success:
                    print("Could not read a camera frame; ending session.")
                    break
                landmarks = tracker.detect(frame)
                feedback = session.update(landmarks, frame.shape, time.monotonic())
                draw_pose(frame, landmarks)
                for row, label in enumerate(
                    (f"Squat | Reps: {session.counter.rep_count}", feedback,
                     "R: recalibrate   Q: quit" + ("   [REC]" if record else "")), 1
                ):
                    cv2.putText(frame, label, (20, row * 32), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                                (0, 255, 255), 2)
                if record:
                    if writer is None:
                        target = Path(recording_directory)
                        target.mkdir(parents=True, exist_ok=True)
                        filename = datetime.now().strftime("squat_session_%Y%m%d_%H%M%S_%f.mp4")
                        candidate = target / filename
                        fps = camera.get(cv2.CAP_PROP_FPS)
                        writer = cv2.VideoWriter(str(candidate), cv2.VideoWriter_fourcc(*"mp4v"),
                                                 fps if 1 <= fps <= 240 else 20.0,
                                                 (frame.shape[1], frame.shape[0]))
                        if not writer.isOpened():
                            raise RuntimeError("Could not start MP4 recording. Try without --record.")
                        recording_path = candidate
                    writer.write(frame)
                cv2.imshow("FitVision AI - Squat Detection", frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27):
                    break
                if key == ord("r"):
                    session = SquatSession()
    finally:
        camera.release()
        if writer is not None:
            writer.release()
        cv2.destroyAllWindows()
    if recording_path:
        print(f"Video saved: {recording_path}")


if __name__ == "__main__":
    run_squat()
