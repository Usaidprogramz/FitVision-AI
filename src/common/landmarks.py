"""MediaPipe landmark indices and safe 2D pixel projection."""
from math import isfinite

ARMS = {"left": (11, 13, 15), "right": (12, 14, 16)}
LEGS = {"left": (23, 25, 27), "right": (24, 26, 28)}


def pixel_point(landmarks, index, width, height, threshold=0.5):
    if index >= len(landmarks):
        return None
    point = landmarks[index]
    visibility = getattr(point, "visibility", None)
    if (visibility is None or not isfinite(visibility) or visibility < threshold
            or not (0 <= point.x <= 1 and 0 <= point.y <= 1)):
        return None
    return point.x * width, point.y * height
