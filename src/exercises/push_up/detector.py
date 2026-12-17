"""Push-up pose detector backed by the shared MediaPipe Tasks model."""
from ...common.pose_tracker import PoseTracker


class PushUpPoseDetector(PoseTracker):
    """Expose normalized pose landmarks for the push-up demo."""


if __name__ == "__main__":
    from .main import main
    main()
