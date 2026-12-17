"""Measure both sides of a push-up with MediaPipe Tasks landmarks."""
from math import atan2, degrees

from ...common.angle_calculation import calculate_angle
from ...common.landmarks import ARMS, LEGS, pixel_point


def measure_sides(landmarks, frame_shape):
    height, width = frame_shape[:2]
    measurements = {}
    for side in ARMS:
        indices = ARMS[side] + LEGS[side]
        points = [pixel_point(landmarks, i, width, height) for i in indices]
        if any(point is None for point in points):
            continue
        shoulder, elbow, wrist, hip, knee, ankle = points
        dx, dy = ankle[0] - shoulder[0], ankle[1] - shoulder[1]
        angles = (
            calculate_angle(shoulder, elbow, wrist),
            calculate_angle(shoulder, hip, knee),
            degrees(atan2(abs(dy), abs(dx))) if dx or dy else None,
        )
        if all(angle is not None for angle in angles):
            measurements[side] = (*angles, min(landmarks[i].visibility for i in indices))
    return measurements
