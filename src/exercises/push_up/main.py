"""Push-up webcam demo. Use a side-on view with your full body visible."""
import cv2

from ...common.camera import open_camera, read_frame, release_camera, show_frame
from ...common.drawing import draw_pose, draw_status
from .angle import measure_sides
from .counter import PushUpCounter
from .detector import PushUpPoseDetector


def main(camera_index=0):
    cap = open_camera(camera_index)
    window_used = False
    try:
        with PushUpPoseDetector() as detector:
            counter = PushUpCounter()
            active_side = None
            while True:
                frame = read_frame(cap)
                landmarks = detector.detect(frame)
                draw_pose(frame, landmarks)
                measurements = measure_sides(landmarks, frame.shape)
                side = active_side if active_side in measurements else max(
                    measurements, key=lambda item: measurements[item][-1], default=None
                )
                if side != active_side:
                    counter.update(None, None, None)
                active_side = side

                if side is None:
                    count, state = counter.update(None, None, None)
                    feedback = "Show your whole body from the side."
                else:
                    elbow, hip, orientation, _ = measurements[side]
                    count, state = counter.update(elbow, hip, orientation)
                    feedback = (f"{side.title()} elbow: {elbow:.0f} deg | Hip: {hip:.0f} deg"
                                if state != "WAITING" else "Start at the top with your body straight.")

                frame = cv2.flip(frame, 1)  # Mirror the preview, not the landmarks used to label sides.
                draw_status(frame, (f"Push-up | Reps: {count} | {state}", feedback, "R: reset   Q: quit"))
                window_used = True
                key = show_frame("FitVision AI - Push-Up Detection", frame)
                if key in (ord("q"), 27):
                    break
                if key == ord("r"):
                    counter.reset()
    finally:
        release_camera(cap, window_used=window_used)


if __name__ == "__main__":
    main()
