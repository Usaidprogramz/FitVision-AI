"""MediaPipe webcam application. Run as a module from the repository root."""
import time
import cv2
import mediapipe as mp

from .config import (
    MODEL_PATH, LOG_DIR, CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT,
    EXTENDED_ANGLE, CURLED_ANGLE, MIN_VISIBILITY, SMOOTHING_ALPHA,
    REP_COOLDOWN_SECONDS, WINDOW_TITLE
)
from .angle_calculation import calculate_angle, angle_from_vertical, ExponentialMovingAverage
from .arm_selector import select_visible_arm
from .rep_counter import BicepCurlRepCounter
from .feedback import FormAnalyzer, get_posture_feedback
from .csv_logger import WorkoutCSVLogger
from .drawing import draw_pose, draw_panel

def _midpoint(a,b):
    return ((a[0]+b[0])/2, (a[1]+b[1])/2)

def run():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(f"Pose model missing: {MODEL_PATH}")
    camera = cv2.VideoCapture(CAMERA_INDEX)
    if not camera.isOpened():
        raise RuntimeError("Cannot open webcam. Check CAMERA_INDEX and close other camera apps.")
    camera.set(cv2.CAP_PROP_FRAME_WIDTH,CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT,CAMERA_HEIGHT)

    counter = BicepCurlRepCounter(EXTENDED_ANGLE,CURLED_ANGLE,REP_COOLDOWN_SECONDS)
    smoother, analyzer, logger = ExponentialMovingAverage(SMOOTHING_ALPHA), FormAnalyzer(), WorkoutCSVLogger(LOG_DIR)
    feedback, arm_name, last_score = "Stand where your upper body is visible.", "--", None
    start = time.monotonic()
    last_timestamp = -1

    options = mp.tasks.vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=mp.tasks.vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5
    )
    try:
        with mp.tasks.vision.PoseLandmarker.create_from_options(options) as detector:
            while True:
                ok,frame = camera.read()
                if not ok:
                    print("Webcam frame could not be read.")
                    break
                frame = cv2.flip(frame,1)
                h,w = frame.shape[:2]
                rgb = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
                image = mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb)
                timestamp = max(last_timestamp+1,int((time.monotonic()-start)*1000))
                last_timestamp = timestamp
                result = detector.detect_for_video(image,timestamp)
                angle = None

                if result.pose_landmarks:
                    lms = result.pose_landmarks[0]
                    draw_pose(frame,lms,MIN_VISIBILITY)
                    arm = select_visible_arm(lms,w,h,MIN_VISIBILITY)
                    if arm:
                        arm_name = arm.side
                        raw = calculate_angle(arm.shoulder,arm.elbow,arm.wrist)
                        angle = smoother.update(raw)
                        shoulder_mid = _midpoint(
                            (lms[11].x*w,lms[11].y*h),(lms[12].x*w,lms[12].y*h))
                        hip_mid = _midpoint(
                            (lms[23].x*w,lms[23].y*h),(lms[24].x*w,lms[24].y*h))
                        torso = angle_from_vertical(shoulder_mid,hip_mid)
                        arm_tilt = angle_from_vertical(arm.shoulder,arm.elbow)
                        feedback = get_posture_feedback(angle,torso,arm_tilt)

                        if counter.is_tracking_rep and angle is not None:
                            analyzer.update(angle,arm.shoulder,arm.elbow,torso,arm.visibility)
                        event = counter.update(angle,timestamp/1000)
                        if event:
                            metrics = analyzer.finish_rep()
                            last_score = metrics["total_form_score"]
                            logger.log_rep(event.number,arm.side,metrics)
                            print(f"Rep {event.number}: score {last_score}/100")
                    else:
                        smoother.reset()
                        feedback = "Arm landmarks unclear. Adjust your position."
                else:
                    smoother.reset()
                    feedback = "No person detected. Move into camera view."

                draw_panel(frame,arm_name,angle,counter.repetitions,feedback,last_score)
                cv2.imshow(WINDOW_TITLE,frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        camera.release()
        cv2.destroyAllWindows()
    print(f"Workout complete. Reps: {counter.repetitions}")
    print(f"CSV log: {logger.path}")

if __name__ == "__main__":
    run()
