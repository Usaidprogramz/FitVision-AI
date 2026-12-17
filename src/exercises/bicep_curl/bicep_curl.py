"""MediaPipe webcam application for bicep-curl analysis.

Run from the repository root:
    python -m src.exercises.bicep_curl.bicep_curl
"""
import time

import cv2
import mediapipe as mp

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
from ...common.config import LOG_DIRECTORY, MODEL_PATH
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
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"MediaPipe model not found: {MODEL_PATH}. "
            "Place pose_landmarker_lite.task in the models folder."
        )

    camera = cv2.VideoCapture(camera_index)
    if not camera.isOpened():
        camera.release()
        raise RuntimeError(
            f"Could not open camera {camera_index}. Check Windows camera "
            "permissions and close other apps using the webcam."
        )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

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
    session_start = time.monotonic()
    previous_timestamp_ms = -1
    frames_processed = 0

    options = mp.tasks.vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    try:
        with mp.tasks.vision.PoseLandmarker.create_from_options(options) as detector:
            while True:
                success, frame = camera.read()
                if not success:
                    print("Webcam frame could not be read; ending session.")
                    break

                frame = cv2.flip(frame, 1)
                height, width = frame.shape[:2]
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb_frame,
                )

                timestamp_ms = max(
                    previous_timestamp_ms + 1,
                    int((time.monotonic() - session_start) * 1000),
                )
                previous_timestamp_ms = timestamp_ms
                result = detector.detect_for_video(mp_image, timestamp_ms)

                elbow_angle = None
                landmarks = result.pose_landmarks[0] if result.pose_landmarks else []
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
                    event = counter.update(elbow_angle, timestamp_ms / 1000.0)
                    if counter.is_tracking_rep or event is not None:
                        analyzer.update(
                            elbow_angle, arm.shoulder, arm.elbow, torso_tilt, arm.visibility
                        )
                    if event is not None:
                        metrics = analyzer.finish_rep()
                        last_score = metrics["total_form_score"]
                        logger.log_rep(event.number, arm.side, metrics)
                        print(f"Rep {event.number} completed | minimum angle: "
                              f"{event.minimum_angle:.1f} | score: {last_score if last_score is not None else 'N/A'}")
                    elif previous_state == counter.CURLING and not counter.is_tracking_rep:
                        analyzer.reset()  # Cooldown rejected the attempt.

                draw_panel(
                    frame, active_side or "--", elbow_angle, counter.repetitions,
                    feedback, last_score, PANEL_WIDTH
                )
                cv2.imshow(WINDOW_TITLE, frame)
                frames_processed += 1
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        camera.release()
        cv2.destroyAllWindows()

    print("\nWorkout session finished.")
    print(f"Completed repetitions: {counter.repetitions}")
    print(f"Frames processed: {frames_processed}")
    if logger.path.is_file():
        print(f"CSV workout log: {logger.path}")


if __name__ == "__main__":
    run_bicep_curl()
