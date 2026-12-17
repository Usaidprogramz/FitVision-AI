"""Legacy squat launch module; importing it does not open a camera."""
from .pose_detection import run_squat


if __name__ == "__main__":
    run_squat()
