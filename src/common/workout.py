"""Shared live controls, timing, display and local output for the three exercises."""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import time

import cv2

from .camera import open_camera, read_frame, release_camera, show_frame
from .config import LOG_DIRECTORY, PROJECT_ROOT
from .csv_logger import EXERCISES, WorkoutCSVLogger
from .drawing import draw_pose, draw_status
from .pose_tracker import PoseTracker


@dataclass(frozen=True)
class Reading:
    """A single frame. Metrics are populated only on a completed repetition."""
    reps: int
    side: str | None
    angle: float | None
    phase: str
    feedback: str
    metrics: dict | None = None
    score: float | None = None


class SetClock:
    """Elapsed time since the set started, excluding explicit pauses."""
    def __init__(self):
        self.started = time.monotonic()
        self.paused_at = None

    @property
    def paused(self):
        return self.paused_at is not None

    @property
    def elapsed(self):
        return (self.paused_at if self.paused else time.monotonic()) - self.started

    def toggle(self):
        now = time.monotonic()
        if self.paused:
            self.started += now - self.paused_at
            self.paused_at = None
        else:
            self.paused_at = now


class SquatVideo:
    """Lazy writer, preserving the first frame's dimensions if the camera changes."""
    def __init__(self, directory):
        self.directory = Path(directory)
        self.writer = None
        self.path = None

    def write(self, frame, camera, reps):
        if self.writer is None:
            self.directory.mkdir(parents=True, exist_ok=True)
            candidate = self.directory / datetime.now().strftime("squat_session_%Y%m%d_%H%M%S_%f.mp4")
            fps = camera.get(cv2.CAP_PROP_FPS)
            self.size = (frame.shape[1], frame.shape[0])
            self.writer = cv2.VideoWriter(str(candidate), cv2.VideoWriter_fourcc(*"mp4v"),
                                          fps if 1 <= fps <= 240 else 20.0, self.size)
            if not self.writer.isOpened():
                raise RuntimeError("Could not start MP4 recording. Try without --record.")
            self.path = candidate
        video = frame.copy() if (frame.shape[1], frame.shape[0]) == self.size else cv2.resize(frame, self.size)
        cv2.putText(video, f"Squat | Reps: {reps}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .55,
                    (120, 240, 200), 1, cv2.LINE_AA)
        self.writer.write(video)

    def close(self):
        if self.writer is not None:
            self.writer.release()
        if self.path:
            print(f"Video saved: {self.path}")


def run_workout(exercise, session_factory, camera_index, *, goal=0, log_directory=LOG_DIRECTORY, camera_size=None,
                record=False, recording_directory=PROJECT_ROOT / "recordings"):
    """Run one mode. R recalibrates squats or starts a new curl/push-up set."""
    if record and exercise != "squat":
        raise ValueError("Video recording is available only for squats.")
    if not 0 <= goal <= 999:
        raise ValueError("Choose a goal from 0 to 999.")
    title = "FitVision AI - " + EXERCISES[exercise]
    video = SquatVideo(recording_directory) if record else None
    session = session_factory()
    camera = open_camera(camera_index)
    window_used = False
    finished_sets = 0
    log_error = False
    try:
        if camera_size:
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, camera_size[0])
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, camera_size[1])
        with PoseTracker() as tracker:
            clock = SetClock()
            logger = WorkoutCSVLogger(log_directory, exercise) if log_directory is not None else None
            while True:
                frame = read_frame(camera)
                elapsed = clock.elapsed
                if not clock.paused:
                    landmarks = tracker.detect(frame)
                    reading = session.observe(landmarks, frame.shape, elapsed)
                    draw_pose(frame, landmarks)
                    if reading.metrics is not None:
                        print(f"{EXERCISES[exercise]} | Rep {reading.reps} | {elapsed:.1f}s")
                        if logger and not log_error:
                            try:
                                logger.log_rep(reading.reps, reading.side, {
                                    **reading.metrics, "elapsed_seconds": round(elapsed, 2), "goal": goal or None,
                                })
                            except OSError:
                                log_error = True
                                print("CSV unavailable. Counting continues without logging.")
                    if video:
                        video.write(frame, camera, reading.reps)

                # Mirror only the preview. The model and logged sides use the original frame.
                preview = draw_status(cv2.flip(frame, 1), exercise, reading, goal=goal,
                                      elapsed=elapsed, paused=clock.paused, recording=record,
                                      logging=logger is not None, log_error=log_error)
                window_used = True
                key = show_frame(title, preview)
                if key in (ord("q"), ord("Q"), 27):
                    break
                if key == ord(" "):
                    clock.toggle()
                    if clock.paused:
                        session.interrupt()
                elif key in (ord("r"), ord("R")) and not clock.paused:
                    if exercise == "squat":
                        session = session_factory(completed_reps=reading.reps)
                    else:
                        finished_sets += reading.reps
                        session = session_factory()
                        clock = SetClock()
                        if logger:
                            logger = WorkoutCSVLogger(log_directory, exercise)
    except cv2.error as error:
        raise RuntimeError(f"OpenCV could not process the workout: {error}") from error
    finally:
        try:
            if video:
                video.close()
        finally:
            release_camera(camera, window_used=window_used)

    total = finished_sets + reading.reps
    message = f"{EXERCISES[exercise]} finished. {total} completed rep{'s' if total != 1 else ''}."
    if log_error:
        message += " Some reps could not be saved."
    elif log_directory is None:
        message += " CSV saving was off."
    elif total:
        message += " CSV saved locally."
        print(f"Workout logs: {log_directory}")
    print(message)
    return message
