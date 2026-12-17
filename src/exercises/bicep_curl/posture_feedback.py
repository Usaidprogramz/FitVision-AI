"""Explainable prototype form metrics and live coaching cues."""
from dataclasses import dataclass
from ...common.angle_calculation import angle_from_vertical

@dataclass
class Measurements:
    min_elbow: float = 180.0
    max_arm_deviation: float = 0.0
    max_torso_tilt: float | None = None
    visibility_sum: float = 0.0
    frames: int = 0

def _score_lower(value, good, poor):
    if value <= good: return 1.0
    if value >= poor: return 0.0
    return (poor-value)/(poor-good)

class FormAnalyzer:
    def __init__(self):
        self.reset()
    def reset(self):
        self.data = Measurements()
    def update(self, angle, shoulder, elbow, torso_tilt, visibility):
        d = self.data
        d.min_elbow = min(d.min_elbow, angle)
        deviation = angle_from_vertical(shoulder, elbow)
        if deviation is not None:
            d.max_arm_deviation = max(d.max_arm_deviation, deviation)
        if torso_tilt is not None:
            d.max_torso_tilt = max(d.max_torso_tilt or 0.0, torso_tilt)
        d.visibility_sum += visibility
        d.frames += 1
    def finish_rep(self):
        d = self.data
        visibility = d.visibility_sum/d.frames if d.frames else 0.0
        parts = {
            "range_score": 40*_score_lower(d.min_elbow, 65, 150),
            "arm_score": 30*_score_lower(d.max_arm_deviation, 15, 45),
            "torso_score": (20*_score_lower(d.max_torso_tilt, 10, 30)
                            if d.max_torso_tilt is not None else None),
            "visibility_score": 10*max(0, min(1, visibility)),
        }
        result = {
            "minimum_elbow_angle": round(d.min_elbow,1),
            "maximum_arm_deviation": round(d.max_arm_deviation,1),
            "maximum_torso_tilt": (round(d.max_torso_tilt, 1)
                                   if d.max_torso_tilt is not None else None),
            "average_visibility": round(visibility,3),
            **{k: round(v, 1) if v is not None else None for k, v in parts.items()},
            "total_form_score": (round(sum(parts.values()), 1)
                                 if d.frames and all(v is not None for v in parts.values()) else None),
        }
        self.reset()
        return result

def get_posture_feedback(angle, torso_tilt=None, arm_deviation=None):
    if angle is None: return "Make shoulder, elbow and wrist visible."
    if torso_tilt is not None and torso_tilt > 25: return "Try to keep your torso upright."
    if arm_deviation is not None and arm_deviation > 35: return "Keep your upper arm steadier."
    if angle >= 150: return "Arm extended. Begin the curl."
    if angle <= 65: return "Good curl position. Return in a controlled way."
    return "Continue through a controlled range of motion."
