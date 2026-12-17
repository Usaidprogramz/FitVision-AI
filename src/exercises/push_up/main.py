"""Push-up webcam demo. Use a side-on view with your full body visible."""
import cv2

from ...common.drawing import draw_pose
from .angle import measure_sides
from .counter import PushUpCounter
from .detector import PushUpPoseDetector


def main(camera_index=0):
    cap = cv2.VideoCapture(camera_index)
    try:
        if not cap.isOpened():
            raise RuntimeError(f"Could not open camera {camera_index}. Check camera permissions.")
        with PushUpPoseDetector() as detector:
            counter = PushUpCounter()
            active_side = None
            while True:
                success, frame = cap.read()
                if not success:
                    print("Could not read a camera frame; ending session.")
                    break

                frame = cv2.flip(frame, 1)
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

                for row, text in enumerate(
                    (f"Push-up | Reps: {count} | {state}", feedback, "R: reset   Q: quit"), 1
                ):
                    cv2.putText(frame, text, (20, 32 * row), cv2.FONT_HERSHEY_SIMPLEX,
                                0.55, (0, 255, 255), 2)
                cv2.imshow("FitVision AI - Push-Up Detection", frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27):
                    break
                if key == ord("r"):
                    counter.reset()
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
