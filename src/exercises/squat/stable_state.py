
class StableStateDetector:
    """
    Detects stable squat states by checking consecutive video frames.

    A new state is accepted only when it appears for the required
    number of consecutive frames.
    """

    def __init__(self, required_frames=5):
        """
        Initialize the stable state detector.

        Args:
            required_frames: Number of consecutive frames required
                             before accepting a new state.
        """

        # Store the minimum number of frames needed for confirmation.
        self.required_frames = required_frames

        # Store the current state candidate and confirmed stable state.
        self.current_candidate = None
        self.stable_state = None

        # Count consecutive frames containing the same candidate state.
        self.frame_count = 0

    def update(self, new_state):
        """
        Update the detector with a newly detected squat state.

        Args:
            new_state: The latest detected state (STANDING, BOTTOM, or MOVING).

        Returns:
            The confirmed stable state, or None if not yet confirmed.
        """

        # Check whether the new state matches the previous candidate state.
        if new_state == self.current_candidate:

            # Increase the count for consecutive matching frames.
            self.frame_count += 1

        else:

            # Start tracking the new candidate state.
            self.current_candidate = new_state
            self.frame_count = 1

        # Confirm the candidate after enough consecutive frames.
        if self.frame_count >= self.required_frames:

            self.stable_state = self.current_candidate

        # Return the latest confirmed stable state.
        return self.stable_state
