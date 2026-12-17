"""Choose a visible arm and prefer the current side when still trackable."""
from dataclasses import dataclass

from ...common.landmarks import ARMS, pixel_point


@dataclass(frozen=True)
class VisibleArm:
    side: str
    shoulder: tuple[float, float]
    elbow: tuple[float, float]
    wrist: tuple[float, float]
    visibility: float


def select_visible_arm(landmarks, width, height, threshold=0.55, preferred=None):
    arms = {}
    for side, indices in ARMS.items():
        points = [pixel_point(landmarks, i, width, height, threshold) for i in indices]
        if all(point is not None for point in points):
            arms[side] = VisibleArm(side, *points, min(landmarks[i].visibility for i in indices))
    return arms.get(preferred) or max(arms.values(), key=lambda a: a.visibility, default=None)
