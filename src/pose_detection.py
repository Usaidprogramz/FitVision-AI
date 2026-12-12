"""Backward-compatible entry point for the current FitVision AI prototype.

Run from the repository root:
    python src/pose_detection.py
or:
    python -m src.exercises.bicep_curl.bicep_curl
"""
from pathlib import Path
import sys

# Make the repository root importable when this file is executed by path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.exercises.bicep_curl.bicep_curl import run_bicep_curl  # noqa: E402


if __name__ == "__main__":
    run_bicep_curl()
