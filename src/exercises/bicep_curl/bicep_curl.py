"""MediaPipe webcam application for bicep-curl analysis.

Run from the repository root:
    python -m src.exercises.bicep_curl.bicep_curl
"""
import cv2

from .arm_selector import select_visible_arm
from ...common.angle_calculation import (
    ExponentialMovingAverage,
    angle_from_vertical,
    calculate_angle,
)
from .config import (
    ANGLE_SMOOTHING_ALPHA, CAMERA_HEIGHT, CAMERA_INDEX, CAMERA_WIDTH,
    CURLED_ANGLE, EXTENDED_ANGLE, MIN_VISIBILITY,
    PANEL_WIDTH, REP_COOLDOWN_SECONDS, WINDOW_TITLE,
)
from ...common.config import LOG_DIRECTORY
from ...common.camera import open_camera, read_frame, release_camera, show_frame
from ...common.pose_tracker import PoseTracker
from ...common.landmarks import pixel_point
from ...common.csv_logger import WorkoutCSVLogger
from ...common.drawing import draw_panel, draw_pose
from .posture_feedback import FormAnalyzer, get_posture_feedback
from .rep_counter import BicepCurlRepCounter


def _midpoint(first, second):
    return ((first[0] + second[0]) / 2.0,
            (first[1] + second[1]) / 2.0)


def run_bicep_curl(camera_index=CAMERA_INDEX, *, log_directory=LOG_DIRECTORY) -> None:
    """Run one webcam session and save a CSV row for every completed rep."""
    counter = BicepCurlRepCounter(
        extended=EXTENDED_ANGLE,
        curled=CURLED_ANGLE,
        cooldown=REP_COOLDOWN_SECONDS,
    )
    smoother = ExponentialMovingAverage(ANGLE_SMOOTHING_ALPHA)
    analyzer = FormAnalyzer()
    logger = WorkoutCSVLogger(log_directory)

    active_side = None
    feedback = "Stand where your upper body is visible."
    last_score = None
    frames_processed = 0
    log_error = False
    camera = open_camera(camera_index)
    try:
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        with PoseTracker() as tracker:
            while True:
                frame = read_frame(camera)
                height, width = frame.shape[:2]
                landmarks = tracker.detect(frame)

                elbow_angle = None
                if landmarks:
                    draw_pose(frame, landmarks, MIN_VISIBILITY)
                arm = select_visible_arm(
                    landmarks, width, height, MIN_VISIBILITY, preferred=active_side
                )
                raw_angle = calculate_angle(arm.shoulder, arm.elbow, arm.wrist) if arm else None
                if raw_angle is None or arm.side != active_side:
                    # Never finish a repetition using a different arm or after tracking was lost.
                    smoother.reset()
                    counter.reset_pending_rep()
                    analyzer.reset()
                active_side = arm.side if raw_angle is not None else None
                if active_side is None:
                    feedback = ("Arm landmarks unclear. Adjust your position." if landmarks
                                else "No person detected. Move into camera view.")
                else:
                    elbow_angle = smoother.update(raw_angle)
                    shoulders_hips = [
                        pixel_point(landmarks, i, width, height, MIN_VISIBILITY)
                        for i in (11, 12, 23, 24)
                    ]
                    torso_tilt = None
                    if all(point is not None for point in shoulders_hips):
                        torso_tilt = angle_from_vertical(
                            _midpoint(*shoulders_hips[:2]), _midpoint(*shoulders_hips[2:])
                        )
                    upper_arm_deviation = angle_from_vertical(arm.shoulder, arm.elbow)
                    feedback = get_posture_feedback(elbow_angle, torso_tilt, upper_arm_deviation)

                    previous_state = counter.state
                    event = counter.update(elbow_angle, tracker.timestamp / 1000.0)
                    if counter.is_tracking_rep or event is not None:
                        analyzer.update(
                            elbow_angle, arm.shoulder, arm.elbow, torso_tilt, arm.visibility
                        )
                    if event is not None:
                        metrics = analyzer.finish_rep()
                        last_score = metrics["total_form_score"]
                        if not log_error:
                            try:
                                logger.log_rep(event.number, arm.side, metrics)
                            except OSError:
                                log_error = True
                                print("Workout CSV could not be written. Counting continues without logging.")
                        print(f"Rep {event.number} completed | minimum angle: "
                              f"{event.minimum_angle:.1f} | score: {last_score if last_score is not None else 'N/A'}")
                    elif previous_state == counter.CURLING and not counter.is_tracking_rep:
                        analyzer.reset()  # Cooldown rejected the attempt.

                frame = cv2.flip(frame, 1)  # Mirror the preview, not the landmarks used to label sides.
                draw_panel(
                    frame, active_side or "--", elbow_angle, counter.repetitions,
                    feedback, last_score, PANEL_WIDTH
                )
                if log_error:
                    cv2.putText(frame, "CSV logging unavailable", (12, frame.shape[0] - 12),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 220, 255), 1, cv2.LINE_AA)
                frames_processed += 1
                if show_frame(WINDOW_TITLE, frame) in (ord("q"), 27):
                    break
    finally:
        release_camera(camera, window_used=frames_processed > 0)

    print("\nWorkout session finished.")
    print(f"Completed repetitions: {counter.repetitions}")
    print(f"Frames processed: {frames_processed}")
    if logger.path.is_file():
        print(f"CSV workout log: {logger.path}")


if __name__ == "__main__":
    run_bicep_curl()
