import numpy as np


class SquatCalibration:
    """
    Calibrate squat detection using the user's standing and squat angles.

    Collects angle measurements and calculates personalized
    thresholds for identifying squat positions.
    """

    def __init__(self):
        # Store knee angle measurements collected during standing
        self.standing_angles = []

        # Store knee angle measurements collected during squatting
        self.squat_angles = []

        # Initialize the median standing angle
        self.standing_average = None

        # Initialize the lowest squat angle estimate
        self.lowest_squat_angle = None

        # Initialize personalized squat detection thresholds
        self.standing_threshold = None
        self.bottom_threshold = None
        self.depth_threshold = None

    def add_standing_angle(self, angle):
        """
        Store a knee angle measurement collected while standing.

        Args:
            angle: The measured knee angle in degrees.
        """

        # Add the standing angle to the collected measurements
        self.standing_angles.append(angle)

    def add_squat_angle(self, angle):
        """
        Store a knee angle measurement collected while squatting.

        Args:
            angle: The measured knee angle in degrees.
        """

        # Add the squat angle to the collected measurements
        self.squat_angles.append(angle)

    def calculate_thresholds(self):
        """
        Calculate personalized thresholds from collected measurements.

        Requires at least 10 standing and 10 squat measurements.

        Returns:
            A dictionary containing the calculated angles
            and personalized detection thresholds.

        Raises:
            ValueError: If there are not enough measurements.
        """

        # Check whether enough standing measurements are available
        if len(self.standing_angles) < 10:
            raise ValueError("Not enough standing measurements.")

        # Check whether enough squat measurements are available
        if len(self.squat_angles) < 10:
            raise ValueError("Not enough squat measurements.")

        # Calculate the median of the standing angle measurements
        self.standing_average = float(
            np.median(self.standing_angles)
        )

        # Estimate the lowest squat angle using the 10th percentile
        self.lowest_squat_angle = float(
            np.percentile(self.squat_angles, 10)
        )

        if self.standing_average < 150 or self.standing_average - self.lowest_squat_angle < 30:
            raise ValueError("Could not calibrate: show upright and bent knees.")
        # Calculate personalized thresholds based on collected angles
        self.standing_threshold = max(
            150,
            self.standing_average - 15
        )

        self.bottom_threshold = (
            self.lowest_squat_angle + 20
        )

        self.depth_threshold = (
            self.lowest_squat_angle + 10
        )

        # Ensure the thresholds remain in a sensible order
        self.bottom_threshold = min(
            self.bottom_threshold,
            self.standing_threshold - 10
        )

        self.depth_threshold = min(
            self.depth_threshold,
            self.bottom_threshold
        )

        # Return the calibration results rounded to one decimal place
        return {
            "standing_average": round(self.standing_average, 1),
            "lowest_squat_angle": round(self.lowest_squat_angle, 1),
            "standing_threshold": round(self.standing_threshold, 1),
            "bottom_threshold": round(self.bottom_threshold, 1),
            "depth_threshold": round(self.depth_threshold, 1)
        }