# Joint angle calculations
"""Angle and smoothing utilities."""
from math import acos, atan2, degrees, hypot, isfinite

def calculate_angle(a, b, c):
    """Return angle ABC in degrees, or None for invalid points."""
    if a is None or b is None or c is None:
        return None
    bax, bay = a[0]-b[0], a[1]-b[1]
    bcx, bcy = c[0]-b[0], c[1]-b[1]
    ma, mb = hypot(bax, bay), hypot(bcx, bcy)
    if not all(isfinite(v) and v > 0 for v in (ma, mb)):
        return None
    cosine = (bax*bcx + bay*bcy)/(ma*mb)
    return degrees(acos(max(-1.0, min(1.0, cosine))))

def angle_from_vertical(top, bottom):
    if top is None or bottom is None:
        return None
    dx, dy = bottom[0]-top[0], bottom[1]-top[1]
    if dx == 0 and dy == 0:
        return None
    return abs(degrees(atan2(dx, dy)))

class ExponentialMovingAverage:
    """Smooth noisy angle measurements."""
    def __init__(self, alpha=0.35):
        if not 0 < alpha <= 1:
            raise ValueError("alpha must be in (0, 1]")
        self.alpha, self.value = alpha, None
    def update(self, value):
        if value is None:
            return self.value
        self.value = float(value) if self.value is None else (
            self.alpha*float(value) + (1-self.alpha)*self.value
        )
        return self.value
    def reset(self):
        self.value = None
