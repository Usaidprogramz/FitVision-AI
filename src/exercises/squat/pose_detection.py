
import os
import time

import cv2
import mediapipe as mp

from src.exercises.squat.angle_calculation import calculate_angle
from src.exercises.squat.angle_smoothing import AngleSmoother
from src.exercises.squat.calibration import SquatCalibration
from src.exercises.squat.landmarks import get_squat_landmarks
from src.exercises.squat.rep_counter import SquatCounter
from src.exercises.squat.squat_depth import check_squat_depth
from src.exercises.squat.squat_feedback import get_squat_feedback
from src.exercises.squat.squat_states import detect_squat_state

# ==========================================
# 1. MEDIAPIPE COMPONENTS
# ==========================================

# Access the MediaPipe Tasks API components required for pose detection.
BaseOptions = mp.tasks.BaseOptions
PoseLandmarker = mp.tasks.vision.PoseLandmarker
PoseLandmarkerOptions = mp.tasks.vision.PoseLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode


# ==========================================
# 2. CONFIGURE POSE DETECTOR
# ==========================================

# Configure the pose detection model and its operating settings.
options = PoseLandmarkerOptions(
    base_options=BaseOptions(
        # Load the lightweight MediaPipe pose detection model.
        model_asset_path="models/pose_landmarker_lite.task"
    ),

    # Use VIDEO mode to process consecutive webcam frames.
    running_mode=RunningMode.VIDEO,

    # Detect only one person at a time.
    num_poses=1,

    # Set minimum confidence levels for reliable pose detection.
    min_pose_detection_confidence=0.5,
    min_pose_presence_confidence=0.5,
    min_tracking_confidence=0.5
)


# ==========================================
# 3. INITIALIZE VARIABLES
# ==========================================

# Initialize camera and video recording objects.
camera = None
video_writer = None

# Initialize the squat repetition counter and knee-angle smoother.
counter = SquatCounter()
angle_smoother = AngleSmoother(window_size=5)

# Create the calibration object for personalized squat measurements.
calibration = SquatCalibration()

# Track the current calibration phase and its starting time.
calibration_phase = "STANDING"
calibration_phase_start = None

# Define the time required for each calibration phase (in seconds).
standing_duration = 3
squat_duration = 8

# Store calibration status and any error message.
calibrated = False
calibration_error = ""

# Define initial knee-angle thresholds for squat detection and depth evaluation.
standing_threshold = 160
bottom_threshold = 100
depth_threshold = 90
deep_threshold = 70

# Record the application start time and initialize the video frame timestamp.
start_time = time.monotonic()
frame_timestamp = 0


# ==========================================
# 4. VIDEO RECORDING VARIABLES
# ==========================================

# Create the recordings directory if it does not already exist.
os.makedirs("recordings", exist_ok=True)

# Track whether video recording has started.
recording_started = False

# Generate a unique filename using the current date and time.
video_filename = time.strftime(
    "squat_session_%Y%m%d_%H%M%S.mp4"
)


# ==========================================
# 5. START POSE DETECTION
# ==========================================

try:

    # Create and manage the MediaPipe pose detector.
    with PoseLandmarker.create_from_options(options) as landmarker:

        # Open the default webcam (camera index 0).
        camera = cv2.VideoCapture(0)

        # Stop execution if the webcam cannot be opened.
        if not camera.isOpened():
            raise RuntimeError("Camera not found!")

        # Start the initial calibration timer.
        calibration_phase_start = time.monotonic()

        # Display startup information and calibration instructions.
        print("FitVision AI - Squat Detection Started!")
        print("Calibration started.")
        print("First: Stand straight for 3 seconds.")
        print("Then: Perform slow squats for 8 seconds.")

        while True:

            # ==================================
            # CAPTURE WEBCAM FRAME
            # ==================================

            # Read the next frame from the webcam.
            success, frame = camera.read()

            # Stop the loop if the frame cannot be captured.
            if not success:
                print("Cannot read camera frame!")
                break

            # Convert the frame from OpenCV BGR format to RGB.
            rgb_frame = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            # Convert the RGB frame into a MediaPipe image object.
            mp_image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=rgb_frame
            )

            # Calculate the elapsed time in milliseconds.
            elapsed_time = int(
                (time.monotonic() - start_time) * 1000
            )

            # Ensure every video frame has a strictly increasing timestamp.
            frame_timestamp = max(
                frame_timestamp + 1,
                elapsed_time
            )

            # Process the current frame using MediaPipe video pose detection.
            results = landmarker.detect_for_video(
                mp_image,
                frame_timestamp
            )

            # Extract the frame height and width for coordinate calculations.
            height, width, _ = frame.shape



            # ==================================
            # 6. INITIALIZE VIDEO RECORDING ONCE
            # ==================================

            # Initialize the video writer only once during the session.
            if not recording_started:

                # Select the MP4 video encoding format.
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")

                # Create the video writer with the output path,
                # encoding format, frame rate, and frame dimensions.
                video_writer = cv2.VideoWriter(
                    os.path.join("recordings", video_filename),
                    fourcc,
                    20.0,
                    (width, height)
                )

                # Stop execution if the video writer cannot be initialized.
                if not video_writer.isOpened():
                    raise RuntimeError(
                        "Could not start video recording!"
                    )

                # Mark video recording as successfully started.
                recording_started = True

                print("Video recording started!")

            # ==================================
            # 7. CHECK BODY DETECTION
            # ==================================

            # Continue processing when MediaPipe detects a body.
            if results.pose_landmarks:

                # Get the landmarks of the first detected person.
                pose_landmarks = results.pose_landmarks[0]

                # Draw body landmarks
                # Convert normalized landmark coordinates into pixel positions.
                for landmark in pose_landmarks:

                    x = int(landmark.x * width)
                    y = int(landmark.y * height)

                    # Draw only landmarks located inside the video frame.
                    if 0 <= x < width and 0 <= y < height:

                        # Display each valid landmark as a green circle.
                        cv2.circle(
                            frame,
                            (x, y),
                            5,
                            (0, 255, 0),
                            -1
                        )

                # ==================================
                # 8. EXTRACT SQUAT LANDMARKS
                # ==================================

                # Extract the hip, knee, and ankle landmarks
                # required for squat analysis.
                points = get_squat_landmarks(
                    pose_landmarks
                )

                # Collect the three required landmarks from the left leg.
                left_points = [
                    points["left_hip"],
                    points["left_knee"],
                    points["left_ankle"]
                ]

                # Collect the three required landmarks from the right leg.
                right_points = [
                    points["right_hip"],
                    points["right_knee"],
                    points["right_ankle"]
                ]

                # Find the lowest visibility confidence among the
                # three landmarks of the left leg.
                left_visibility = min(
                    point.visibility for point in left_points
                )

                # Find the lowest visibility confidence among the
                # three landmarks of the right leg.
                right_visibility = min(
                    point.visibility for point in right_points
                )

                # Select side with better visibility
                # Compare both legs to select the more reliable side.
                if left_visibility >= right_visibility:

                    selected_points = left_points
                    selected_side = "LEFT"
                    visibility = left_visibility

                else:

                    selected_points = right_points
                    selected_side = "RIGHT"
                    visibility = right_visibility

                # ==================================
                # 9. CHECK LANDMARK RELIABILITY
                # ==================================

                # Continue squat analysis only when the selected
                # leg landmarks meet the minimum visibility threshold.
                if visibility >= 0.5:

                    # Extract the selected leg's hip, knee, and ankle.
                    hip, knee, ankle = selected_points

                    # Calculate the knee joint angle using the
                    # coordinates of the hip, knee, and ankle.
                    raw_angle = calculate_angle(
                        [hip.x, hip.y],
                        [knee.x, knee.y],
                        [ankle.x, ankle.y]
                    )

                    # Smooth the calculated angle to reduce
                    # sudden fluctuations between video frames.
                    angle = angle_smoother.update(raw_angle)

 
                   # ==================================
                    # 10. PERSONAL CALIBRATION
                    # ==================================

                    # Perform personal calibration until successful
                    # or until the calibration process fails.
                    if not calibrated and calibration_phase != "FAILED":

                        # Calculate the time elapsed in the current
                        # calibration phase.
                        phase_elapsed = (
                            time.monotonic() - calibration_phase_start
                        )

                        # ==================================
                        # STANDING CALIBRATION PHASE
                        # ==================================

                        if calibration_phase == "STANDING":

                            # Collect standing measurements during
                            # the configured calibration duration.
                            if phase_elapsed < standing_duration:

                                # Store the current knee angle as a
                                # standing measurement.
                                calibration.add_standing_angle(angle)

                                # Display instructions to the user.
                                message = "Calibration: Stand straight"

                            else:

                                # Move to the squat calibration phase
                                # after the standing duration ends.
                                calibration_phase = "SQUAT"
                                calibration_phase_start = time.monotonic()

                                # Ask the user to begin performing slow squats.
                                message = "Now perform slow squats"

                        # ==================================
                        # SQUAT CALIBRATION PHASE
                        # ==================================

                        elif calibration_phase == "SQUAT":

                            # Collect squat measurements during
                            # the configured squat calibration duration.
                            if phase_elapsed < squat_duration:

                                # Store the current knee angle as a
                                # squat measurement.
                                calibration.add_squat_angle(angle)

                                # Display squat calibration instructions.
                                message = "Calibration: Perform slow squats"

                            else:

                                # Calculate personalized thresholds after
                                # completing both calibration phases.
                                try:

                                    values = calibration.calculate_thresholds()

                                    # Calculate the user's movement range
                                    # using standing and lowest squat angles.
                                    movement_range = (
                                        values["standing_average"]
                                        - values["lowest_squat_angle"]
                                    )

                                    # Reject calibration if the detected
                                    # movement range is too small.
                                    if movement_range < 25:
                                        raise ValueError(
                                            "Not enough difference between standing and squat angles."
                                        )

                                    # Store the personalized standing threshold.
                                    standing_threshold = values[
                                        "standing_threshold"
                                    ]

                                    # Store the personalized bottom threshold.
                                    bottom_threshold = values[
                                        "bottom_threshold"
                                    ]

                                    # Store the personalized squat depth threshold.
                                    depth_threshold = values[
                                        "depth_threshold"
                                    ]

                                    # Mark calibration as successfully completed.
                                    calibrated = True

                                    # Initialize a fresh repetition counter
                                    # after calibration.
                                    counter = SquatCounter()

                                    # Reset angle smoothing before normal
                                    # squat detection begins.
                                    angle_smoother.reset()

                                    # Display the calibration results.
                                    print("\nCalibration successful!")
                                    print(values)

                                    # Inform the user that calibration is complete.
                                    message = "Calibration complete!"

                                # Handle errors during threshold calculation
                                # or calibration validation.
                                except ValueError as error:

                                    # Mark the calibration phase as failed.
                                    calibration_phase = "FAILED"
                                    calibration_error = str(error)

                                    # Display a calibration failure message.
                                    message = "Calibration failed!"

                                    # Print the reason for calibration failure.
                                    print("Calibration failed:", error)

 
                   # ==================================
                    # 11. NORMAL SQUAT DETECTION
                    # ==================================

                    # Start normal squat analysis after successful calibration.
                    if calibrated:

                        # Identify the current squat movement state
                        # using the personalized knee-angle thresholds.
                        squat_state = detect_squat_state(
                            angle,
                            standing_threshold=standing_threshold,
                            bottom_threshold=bottom_threshold
                        )

                        # Evaluate the user's squat depth using
                        # the personalized depth thresholds.
                        depth_status = check_squat_depth(
                            angle,
                            standing_threshold=standing_threshold,
                            depth_threshold=depth_threshold,
                            deep_threshold=deep_threshold
                        )

                        # Generate user-friendly feedback based
                        # on the detected squat depth.
                        feedback = get_squat_feedback(
                            depth_status
                        )

                        # Update repetition counter
                        # Count a completed repetition only when the
                        # required target squat depth has been reached.
                        rep_count = counter.update(
                            squat_state,
                            depth_status == "TARGET DEPTH REACHED"
                        )

                        # Display knee angle
                        # Show the current smoothed knee angle on the frame.
                        cv2.putText(
                            frame,
                            f"Knee Angle: {int(angle)}",
                            (30, 50),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.8,
                            (0, 255, 0),
                            2
                        )

                        # Display squat state
                        # Show the user's current movement state.
                        cv2.putText(
                            frame,
                            f"Squat State: {squat_state}",
                            (30, 90),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (255, 255, 0),
                            2
                        )

                        # Display selected side
                        # Indicate which leg is being used for angle calculation.
                        cv2.putText(
                            frame,
                            f"Side: {selected_side}",
                            (30, 130),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (0, 255, 255),
                            2
                        )

                        # Display feedback
                        # Show the exercise instruction generated by the feedback module.
                        cv2.putText(
                            frame,
                            f"Feedback: {feedback}",
                            (30, 170),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (0, 255, 255),
                            2
                        )

                        # Display squat depth
                        # Show the current squat depth classification.
                        cv2.putText(
                            frame,
                            f"Squat Depth: {depth_status}",
                            (30, 210),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (255, 255, 0),
                            2
                        )

                        # Display repetition count
                        # Show the total number of completed squat repetitions.
                        cv2.putText(
                            frame,
                            f"Reps: {counter.rep_count}",
                            (30, 260),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.9,
                            (0, 255, 255),
                            2
                        )

                        # Display personalized thresholds
                        # Show the angle thresholds calculated during calibration.
                        cv2.putText(
                            frame,
                            f"Standing: {standing_threshold:.0f} "
                            f"Bottom: {bottom_threshold:.0f} "
                            f"Depth: {depth_threshold:.0f} "
                            f"Deep: {deep_threshold:.0f}",
                            (30, 300),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (255, 255, 255),
                            2
                        )

                    else:

                        # Display calibration progress
                        # Show the current knee angle while calibration is running.
                        cv2.putText(
                            frame,
                            f"Angle: {int(angle)}",
                            (30, 50),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.8,
                            (0, 255, 0),
                            2
                        )

                        # Calculate the remaining standing calibration time.
                        if calibration_phase == "STANDING":

                            remaining = max(
                                0,
                                standing_duration - int(
                                    time.monotonic() - calibration_phase_start
                                )
                            )

                            # Display the remaining standing time.
                            message = f"Stand straight: {remaining}s"

                        # Calculate the remaining squat calibration time.
                        elif calibration_phase == "SQUAT":

                            remaining = max(
                                0,
                                squat_duration - int(
                                    time.monotonic() - calibration_phase_start
                                )
                            )

                            # Display the remaining squat calibration time.
                            message = f"Perform slow squats: {remaining}s"

                        # Display an error message if calibration has failed.
                        elif calibration_phase == "FAILED":

                            message = "Calibration failed - press Q"

                        # Display the current calibration instruction.
                        cv2.putText(
                            frame,
                            message,
                            (30, 100),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (0, 255, 255),
                            2
                        )

                        # Display the calibration error on the video frame.
                        if calibration_phase == "FAILED":

                            # Limit the displayed error message to 65 characters.
                            cv2.putText(
                                frame,
                                calibration_error[:65],
                                (30, 140),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.5,
                                (0, 0, 255),
                                2
                            )

                else:

                    # Reset unreliable angle measurements
                    # Clear previous smoothed angles when landmark visibility
                    # falls below the required confidence threshold.
                    angle_smoother.reset()

                    # Cancel incomplete repetition
                    # Prevent an incomplete squat from being counted.
                    counter.reset_pending_rep()

                    # Inform the user to move into the camera's view.
                    cv2.putText(
                        frame,
                        "Move into camera view!",
                        (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 0, 255),
                        2
                    )

            else:

                # Reset when no body is detected
                # Clear previous angle measurements if no body is detected.
                angle_smoother.reset()

                # Cancel incomplete repetition
                # Reset pending repetition tracking when the body disappears.
                counter.reset_pending_rep()

                # Display a message when MediaPipe cannot detect a body.
                cv2.putText(
                    frame,
                    "No body detected!",
                    (30, 50),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2
                )

            # ==========================================
            # 12. SAVE AND DISPLAY VIDEO
            # ==========================================

            # Write the processed frame to the session recording.
            if video_writer is not None:
                video_writer.write(frame)

            # Display the live squat detection window.
            cv2.imshow(
                "FitVision AI - Squat Detection",
                frame
            )

            # Press Q to quit
            # Exit the webcam processing loop when Q is pressed.
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break


finally:

    # Release the webcam resource if it was successfully initialized.
    if camera is not None:
        camera.release()

    # Release the video writer and finalize the recording.
    if video_writer is not None:
        video_writer.release()

    # Close all OpenCV display windows.
    cv2.destroyAllWindows()

    # Display a message when squat detection stops.
    print("Squat detection stopped!")

    # Display the saved video location if recording was started.
    if recording_started:
        print(
            "Video saved:",
            os.path.join("recordings", video_filename)
        )
