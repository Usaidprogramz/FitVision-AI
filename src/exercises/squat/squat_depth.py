
def check_squat_depth(
    knee_angle,
    standing_threshold=160,
    depth_threshold=90,
    deep_threshold=70
):
    """
    Evaluate squat depth based on the user's knee angle.

    Args:
        knee_angle: The calculated knee joint angle in degrees.
        standing_threshold: Minimum angle used to identify standing.
        depth_threshold: Angle threshold for reaching the target squat depth.
        deep_threshold: Lower angle threshold for identifying excessive squat depth.

    Returns:
        str: STANDING, SHALLOW SQUAT, TARGET DEPTH REACHED,
             or BELOW TARGET RANGE.
    """

    # Check whether the user is standing upright.
    if knee_angle >= standing_threshold:
        return "STANDING"

    # Check whether the squat is too shallow to reach the target depth.
    elif knee_angle > depth_threshold:
        return "SHALLOW SQUAT"

    # Check whether the user has reached the target squat depth.
    elif knee_angle > deep_threshold:
        return "TARGET DEPTH REACHED"

    # Classify angles below the deep threshold as below the target range.
    else:
        return "BELOW TARGET RANGE"
