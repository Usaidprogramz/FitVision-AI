"""Backward-compatible entry point: python src/pose_detection.py [exercise]."""
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.__main__ import main  # noqa: E402

if __name__ == "__main__":
    main()
