"""OpenCV drawing helpers for exercise overlays."""
import cv2

from .landmarks import pixel_point

CONNECTIONS = (
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (11, 23), (12, 24), (23, 24),
    (23, 25), (25, 27), (27, 31), (24, 26), (26, 28), (28, 32),
)


def draw_pose(frame, landmarks, threshold=0.55):
    height, width = frame.shape[:2]
    points = {}
    for index in {i for pair in CONNECTIONS for i in pair}:
        point = pixel_point(landmarks, index, width, height, threshold)
        if point is not None:
            points[index] = tuple(map(int, point))
    for a, b in CONNECTIONS:
        if a in points and b in points:
            cv2.line(frame, points[a], points[b], (60, 220, 80), 2)
    for point in points.values():
        cv2.circle(frame, point, 5, (0, 210, 255), -1)


def draw_panel(frame, arm, angle, reps, feedback, score, panel_width=320):
    height, width = frame.shape[:2]
    left = max(0, width - panel_width)
    overlay = frame.copy()
    cv2.rectangle(overlay, (left, 0), (width, height), (25, 29, 38), -1)
    cv2.addWeighted(overlay, 0.90, frame, 0.10, 0, frame)
    angle_text = f"{angle:.1f} deg" if angle is not None else "--"
    score_text = f"{score:.1f}/100" if score is not None else "--"
    rows = [
        "FitVision AI | Bicep Curl", f"Arm: {arm}", f"Elbow: {angle_text}",
        f"Repetitions: {reps}", f"Last score: {score_text}", feedback, "Q: quit",
    ]
    for row, label in enumerate(rows, 1):
        scale = 0.55
        text_width = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)[0][0]
        scale *= min(1, max(1, width - left - 24) / max(1, text_width))
        y = row * min(36, max(1, height // (len(rows) + 1)))
        cv2.putText(frame, label, (left + 12, y), cv2.FONT_HERSHEY_SIMPLEX, scale,
                    (220, 235, 245), 1, cv2.LINE_AA)


def draw_status(frame, rows):
    """Fit status/help on small camera frames with a contrasting background."""
    height, width = frame.shape[:2]
    if min(height, width) < 24:
        return
    step = min(28, max(8, height // (len(rows) + 2)))
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.rectangle(frame, (0, 0), (width - 1, step * (len(rows) + 1)), (25, 29, 38), -1)
    for line, label in enumerate(rows, 1):
        text_width = cv2.getTextSize(label, font, 0.55, 1)[0][0]
        scale = 0.55 * min(1, (width - 14) / max(1, text_width), step / 24)
        cv2.putText(frame, label, (7, line * step), font, scale, (220, 235, 245), 1, cv2.LINE_AA)
