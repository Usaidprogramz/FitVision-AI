
def detect_squat_state(knee_angle, standing_threshold=160, bottom_threshold=100):
    """
    Detect the user's current squat position using the knee angle.

    Args:
        knee_angle: The calculated angle of the knee joint in degrees.
        standing_threshold: Minimum angle required to classify the standing position.
        bottom_threshold: Maximum angle required to classify the bottom squat position.

    Returns:
        str: STANDING, BOTTOM, or MOVING based on the knee angle.
    """

    # Check whether the knee angle indicates a standing position.
    if knee_angle >= standing_threshold:
        return "STANDING"

    # Check whether the knee angle indicates the bottom squat position.
    elif knee_angle <= bottom_threshold:
        return "BOTTOM"

    # Classify all angles between the two thresholds as movement.
    else:
        return "MOVING"
