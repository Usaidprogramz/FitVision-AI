"""Compatibility exports for shared angle utilities."""
from ...common.angle_calculation import (
    ExponentialMovingAverage,
    angle_from_vertical,
    calculate_angle,
)

__all__ = ["ExponentialMovingAverage", "angle_from_vertical", "calculate_angle"]
