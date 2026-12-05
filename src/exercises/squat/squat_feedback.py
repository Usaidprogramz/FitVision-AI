
def get_squat_feedback(depth_status):
    """
    Generate feedback messages based on the user's squat depth.

    Args:
        depth_status: The current squat depth classification.

    Returns:
        str: A feedback message describing the user's squat position.
    """

    # Map each squat depth status to its corresponding feedback message.
    feedback_messages = {
        "STANDING": "Stand Straight",
        "SHALLOW SQUAT": "Try Going a Little Lower",
        "TARGET DEPTH REACHED": "Good Depth!",
        "BELOW TARGET RANGE": "You Are Below Your Target Range"
    }

    # Return the matching feedback message.
    # Use a default message if the depth status is not recognized.
    return feedback_messages.get(
        depth_status,
        "Position Not Detected"
    )
