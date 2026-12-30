"""Shared checks for all live exercise modes."""
import os
import sys

import cv2


class CameraError(RuntimeError):
    """A camera or display error a user can act on."""


def open_camera(index):
    try:
        camera = cv2.VideoCapture(index)
    except cv2.error as error:
        raise CameraError(f"Could not open camera {index}. Check desktop camera access.") from error
    if not camera.isOpened():
        camera.release()
        raise CameraError(
            f"Could not open camera {index}. Allow desktop camera access, close other "
            f"apps using it, or try --camera {1 if index == 0 else 0}."
        )
    return camera


def read_frame(camera):
    for _ in range(3):
        try:
            ok, frame = camera.read()
        except cv2.error as error:
            raise CameraError("The webcam stopped providing frames. Check the connection and restart FitVision.") from error
        if ok and frame is not None and frame.size and frame.ndim == 3 and frame.shape[2] == 3:
            return frame
    raise CameraError("The webcam stopped providing frames. Check the connection and restart FitVision.")


def show_frame(title, frame):
    # Qt fails by aborting the process on a headless Linux machine. Report it
    # before calling into OpenCV; Windows and macOS do not use these variables.
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise CameraError("A desktop session is required to show the webcam window.")
    try:
        cv2.imshow(title, frame)
        key = cv2.waitKey(1) & 0xFF
    except cv2.error as error:
        raise CameraError("Could not show the webcam window. Use a desktop with the GUI OpenCV package.") from error

    if key == 255 and cv2.currentUIFramework() != "WAYLAND":
        # Some backends return -1 after the title-bar X, others raise.
        try:
            if cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
                return 27
        except cv2.error:
            return 27
    return key


def release_camera(camera, *, window_used=False):
    camera.release()
    if window_used:
        try:
            cv2.destroyAllWindows()
        except cv2.error:
            pass
