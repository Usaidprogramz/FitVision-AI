import sys

import cv2

# Display a startup message when the webcam program begins
print("Starting FitVision AI webcam...")

# Initialize the default webcam (camera index 0)
camera = cv2.VideoCapture(0)

# Check whether the webcam was opened successfully
if not camera.isOpened():
    print("Camera not found!")
    sys.exit()

print("Camera started successfully!")


# Continuously capture and display webcam frames
while True:

    # Read the next frame from the webcam
    success, frame = camera.read()

    # Stop the loop if the camera frame cannot be read
    if not success:
        print("Unable to read camera frame!")
        break

    # Display the captured frame in a window
    cv2.imshow("FitVision AI - Webcam", frame)

    # Exit the webcam loop when the user presses the Q key
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


# Release the webcam resource
camera.release()

# Close all OpenCV display windows
cv2.destroyAllWindows()

# Display a message after closing the webcam
print("Camera closed successfully!")