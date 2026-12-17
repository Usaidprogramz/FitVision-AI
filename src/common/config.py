"""Paths shared by the desktop exercise demos."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = PROJECT_ROOT / "models" / "pose_landmarker_lite.task"
LOG_DIRECTORY = PROJECT_ROOT / "data" / "workout_logs"
