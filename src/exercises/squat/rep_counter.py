
class SquatCounter:
    """
    Count completed squat repetitions using the user's movement states.

    A repetition is counted when the user reaches the standing position
    again after performing a squat that reaches the target depth.
    """

    def __init__(self):
        """Initialize the repetition counter and its tracking states."""

        # Store the total number of completed squat repetitions.
        self.rep_count = 0

        # Set the initial movement state to standing.
        self.state = "WAITING"

        # Track whether the user has reached the required squat depth.
        self.reached_target_depth = False

    def update(self, squat_state, depth_reached=False):
        """
        Update the squat movement state and count completed repetitions.

        Args:
            squat_state: The current detected movement state.
            depth_reached: Indicates whether the target squat depth was reached.

        Returns:
            int: The total number of completed squat repetitions.
        """

        # Detect the beginning of a squat movement from the standing position.
        if self.state == "WAITING":
            if squat_state == "STANDING":
                self.state = "STANDING"
        elif self.state == "STANDING":

            if squat_state in ["MOVING", "BOTTOM"]:
                self.state = "GOING_UP" if squat_state == "BOTTOM" else "GOING_DOWN"
                self.reached_target_depth = depth_reached

        # Track the user's movement while going down.
        elif self.state == "GOING_DOWN":

            # Remember when the required squat depth is reached.
            if depth_reached:
                self.reached_target_depth = True

            # Change the state when the user reaches the bottom position.
            if squat_state == "BOTTOM":
                self.state = "GOING_UP"

            # Reset the movement if the user returns to standing without
            # reaching the bottom position.
            elif squat_state == "STANDING":
                self.state = "STANDING"
                self.reached_target_depth = False

        # Track the user's movement while returning to standing.
        elif self.state == "GOING_UP":

            # Keep track of whether the target depth was reached.
            if depth_reached:
                self.reached_target_depth = True

            # Complete the repetition when the user returns to standing.
            if squat_state == "STANDING":

                # Count the repetition only if the target depth was reached.
                if self.reached_target_depth:
                    self.rep_count += 1

                # Reset the movement state for the next repetition.
                self.state = "STANDING"
                self.reached_target_depth = False

        # Return the current total repetition count.
        return self.rep_count

    def reset_pending_rep(self):
        """
        Cancel an incomplete repetition without resetting total reps.
        """

        # Return the movement tracker to its initial standing state.
        self.state = "WAITING"

        # Clear the target-depth flag for the next repetition.
        self.reached_target_depth = False
