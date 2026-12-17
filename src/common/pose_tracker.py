"""Small synchronous wrapper around the MediaPipe Tasks video API."""
import time

import cv2
import mediapipe as mp

from .config import MODEL_PATH


class PoseTracker:
    def __init__(self, model_path=MODEL_PATH):
        if not model_path.is_file():
            raise FileNotFoundError(f"MediaPipe model not found: {model_path}")
        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_poses=1,
        )
        self.detector = mp.tasks.vision.PoseLandmarker.create_from_options(options)
        self.started = time.monotonic()
        self.timestamp = -1

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self.detector.close()

    def detect(self, frame):
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        self.timestamp = max(self.timestamp + 1, int((time.monotonic() - self.started) * 1000))
        results = self.detector.detect_for_video(image, self.timestamp)
        return results.pose_landmarks[0] if results.pose_landmarks else []
