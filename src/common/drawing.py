"""OpenCV drawing helpers for exercise overlays."""
import cv2
import numpy as np

from .csv_logger import EXERCISES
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
            cv2.line(frame, points[a], points[b], (183, 240, 58), 3, cv2.LINE_AA)
    for point in points.values():
        cv2.circle(frame, point, 6, (39, 32, 19), -1, cv2.LINE_AA)
        cv2.circle(frame, point, 4, (251, 252, 250), -1, cv2.LINE_AA)


# OpenCV uses BGR. Keep the status area beside the image, never over a joint.
DARK = (31, 22, 15)
PANEL = (45, 33, 23)
LINE = (75, 60, 46)
TEXT = (248, 246, 237)
MUTED = (200, 183, 160)
MINT = (183, 235, 85)
AMBER = (112, 197, 255)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def _caption(canvas, value, x, y, scale=.5, color=TEXT, thickness=1):
    length = cv2.getTextSize(value, FONT, scale, thickness)[0][0]
    scale *= min(1, (canvas.shape[1] - x - 14) / max(length, 1))
    cv2.putText(canvas, value, (x, y), FONT, scale, color, thickness, cv2.LINE_AA)


def _wrap(text, width=276):
    line = ""
    for word in text.split():
        candidate = (line + " " + word).strip()
        if line and cv2.getTextSize(candidate, FONT, .52, 1)[0][0] > width:
            yield line
            line = word
        else:
            line = candidate
    if line:
        yield line


def draw_status(frame, exercise, reading, *, goal, elapsed, paused, recording, logging, log_error):
    """Compose the full preview and sidebar without changing the analysis image."""
    h, w = frame.shape[:2]
    scale = min(896 / w, 600 / h, 1.0)
    if scale < 1:
        frame = cv2.resize(frame, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        h, w = frame.shape[:2]
    height, width = max(520, h), max(320, w)
    view = np.full((height, width + 320, 3), DARK, dtype=np.uint8)
    top, left = (height - h) // 2, (width - w) // 2
    if paused:
        _caption(view, "Paused", width // 2 - 65, height // 2 - 8, 1.1, MINT, 2)
        _caption(view, "Press SPACE to resume", width // 2 - 101, height // 2 + 30, .55)
    else:
        view[top:top+h, left:left+w] = frame

    panel = view[:, width:]
    panel[:] = PANEL
    panel[:4] = MINT if not paused else AMBER
    _caption(panel, "FITVISION  /  AI", 22, 37, .47, MINT)
    minutes, seconds = divmod(int(elapsed), 60)
    _caption(panel, f"{minutes:02d}:{seconds:02d}", 224, 38, .57, TEXT)
    _caption(panel, EXERCISES[exercise], 21, 84, .91, TEXT, 2)
    _caption(panel, "COMPLETED REPS", 23, 125, .45, MUTED)
    _caption(panel, str(reading.reps), 18, 193, 2.05, MINT, 4)
    reached = goal and reading.reps >= goal
    if goal:
        _caption(panel, "Goal reached" if reached else f"Goal  {goal}", 181, 178, .54, MINT if reached else TEXT)
        panel[209:216, 23:297] = LINE
        panel[209:216, 23:23 + round(274 * min(1, reading.reps / goal))] = MINT
    else:
        _caption(panel, "Open set", 194, 178, .5, MUTED)
        panel[214:215, 23:297] = LINE

    side = reading.side.title() if reading.side and not paused else "--"
    angle = f"{reading.angle:.0f} deg" if reading.angle is not None and not paused else "--"
    _caption(panel, "KNEE" if exercise == "squat" else "ELBOW", 23, 249, .43, MUTED)
    _caption(panel, angle, 23, 276, .62)
    _caption(panel, "SIDE", 148, 249, .43, MUTED)
    _caption(panel, side, 148, 276, .58)
    if exercise == "curl":
        _caption(panel, "SCORE", 227, 249, .43, MUTED)
        _caption(panel, f"{reading.score:.1f}" if reading.score is not None else "--", 227, 276, .58)
    panel[298:299, 23:297] = LINE
    phase = "PAUSED" if paused else reading.phase.upper()
    _caption(panel, phase, 23, 333, .57, AMBER if paused or not reading.side else MINT, 2)
    feedback = "Tracking and recording are paused. The camera is still open." if paused else reading.feedback
    for i, line in enumerate(_wrap(feedback)):
        _caption(panel, line, 23, 365 + 23 * i, .52)

    log_label = "CSV error" if log_error else ("CSV on" if logging else "CSV off")
    rec_label = ("Video paused" if paused else "REC") if recording else "Video off"
    _caption(panel, f"{log_label}   /   {rec_label}", 23, height - 78, .46, AMBER if log_error or recording else MUTED)
    panel[height-62:height-61, 23:297] = LINE
    reset = "Recalibrate" if exercise == "squat" else "New set"
    _caption(panel, "Space  Resume" if paused else "Space  Pause", 23, height - 36, .48)
    _caption(panel, "Q  Finish", 208, height - 36, .48)
    if not paused:
        _caption(panel, "R  " + reset, 23, height - 13, .46, MUTED)
    return view
