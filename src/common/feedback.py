"""Shared feedback text helpers."""


def landmark_visibility_feedback(is_visible: bool) -> str:
    return "Body landmarks detected." if is_visible else "Move into camera view and improve lighting."
