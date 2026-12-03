def get_squat_landmarks(pose_landmarks):
    """
    Extract the hip, knee, and ankle landmarks for both legs.

    Uses MediaPipe Pose landmark indices to identify the
    body points required for squat analysis.

    Args:
        pose_landmarks: List of detected body landmarks.

    Returns:
        A dictionary containing the left and right hip,
        knee, and ankle landmarks.
    """

    # Extract left-leg landmarks using MediaPipe landmark indices
    left_hip = pose_landmarks[23]
    left_knee = pose_landmarks[25]
    left_ankle = pose_landmarks[27]

    # Extract right-leg landmarks using MediaPipe landmark indices
    right_hip = pose_landmarks[24]
    right_knee = pose_landmarks[26]
    right_ankle = pose_landmarks[28]

    # Return all six landmarks in a dictionary for squat analysis
    return {
        "left_hip": left_hip,
        "left_knee": left_knee,
        "left_ankle": left_ankle,

        "right_hip": right_hip,
        "right_knee": right_knee,
        "right_ankle": right_ankle
    }