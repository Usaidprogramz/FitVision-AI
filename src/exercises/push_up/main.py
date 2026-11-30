
import cv2

from detector import PushUpPoseDetector
from angle import (
    calculate_body_angles,
    calculate_body_orientation
)
from counter import PushUpCounter


def main():

    # Initialize pose detector
    detector = PushUpPoseDetector()

    # Initialize push-up counter
    counter = PushUpCounter(
        down_threshold=100,
        up_threshold=160,
        max_body_orientation=30,
        min_hip_angle=150,
        max_hip_angle=180
    )

    # Open webcam
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Error: Could not open webcam.")
        detector.close()
        return

    print("FitVision AI - Push-Up Detection")
    print("Press R to reset the counter.")
    print("Press Q to exit.")

    try:

        while True:

            success, frame = cap.read()

            if not success:
                print("Error: Could not read camera frame.")
                break

            # Mirror webcam image
            frame = cv2.flip(frame, 1)

            # Detect body landmarks
            frame, results = detector.detect_pose(frame)

            if results.pose_landmarks:

                # Calculate elbow and hip angles
                angles = calculate_body_angles(
                    results,
                    frame.shape
                )

                # Calculate body orientation
                orientation = calculate_body_orientation(
                    results,
                    frame.shape
                )

                if angles is not None:

                    # Select right-side measurements
                    right_elbow = angles["right_elbow"]
                    right_hip = angles["right_hip"]

                    # Update repetition counter
                    count, state = counter.update(
                        right_elbow,
                        right_hip,
                        orientation
                    )

                    # Display measurements
                    values = [
                        ("Right Elbow", right_elbow),
                        ("Right Hip", right_hip),
                        ("Body Orientation", orientation)
                    ]

                    y = 40

                    for name, value in values:

                        if value is not None:
                            text = f"{name}: {value} degrees"
                        else:
                            text = f"{name}: Not visible"

                        cv2.putText(
                            frame,
                            text,
                            (20, y),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.65,
                            (0, 255, 255),
                            2
                        )

                        y += 35

                    # Display repetition count
                    cv2.putText(
                        frame,
                        f"Reps: {count}",
                        (20, 180),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 0),
                        3
                    )

                    # Display current state
                    cv2.putText(
                        frame,
                        f"State: {state}",
                        (20, 225),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (255, 255, 0),
                        2
                    )

                else:

                    cv2.putText(
                        frame,
                        "Calculating angles...",
                        (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 255),
                        2
                    )

            else:

                # Reset current movement state if body disappears
                counter.state = "WAITING"

                cv2.putText(
                    frame,
                    "No Person Detected",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2
                )

            # Display application window
            cv2.imshow(
                "FitVision AI - Push-Up Detection",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            # Press R to reset repetition counter
            if key == ord("r"):
                counter.reset()
                print("Repetition counter reset.")

            # Press Q to exit
            elif key == ord("q"):
                break

    finally:

        cap.release()
        detector.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
