import math
from collections import deque


class AngleSmoother:
    """
    Smooth joint angle measurements using a moving average.

    A small window of recent angles is stored to reduce sudden
    changes and make angle readings more stable.
    """

    def __init__(self, window_size=5):
        # Set the maximum number of recent angle values to store
        self.window_size = window_size

        # Create a fixed-size queue to store recent angle measurements
        self.angles = deque(maxlen=window_size)

    def update(self, new_angle):
        """
        Add a new angle measurement and return its smoothed value.

        Args:
            new_angle: The latest calculated joint angle.

        Returns:
            The average of the stored angle values, or None
            if the input angle is invalid.
        """

        # Ignore missing angle measurements
        if new_angle is None:
            return None

        # Ignore invalid values such as NaN or infinity
        if not math.isfinite(new_angle):
            return None

        # Add the new angle to the queue
        self.angles.append(new_angle)

        # Calculate the average of the stored angle measurements
        smoothed_angle = sum(self.angles) / len(self.angles)

        # Return the smoothed angle
        return smoothed_angle

    def reset(self):
        """Clear all stored angle measurements."""

        # Remove previous angle values from the queue
        self.angles.clear()