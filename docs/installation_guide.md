# Installation and launch

Use Python 3.12. Create a clean virtual environment and install `requirements.txt`. The [README](../README.md#setup) includes exact Windows PowerShell commands and the equivalent paths for Linux/macOS.

Run one of `python -m src curl`, `python -m src push-up`, or `python -m src squat` from the repository root. Use the environment's Python, not another Python installation. Check `python -m src --help` for the camera and recording options.

If installation says no matching distribution, first verify the Python version and platform (`python --version`). If camera startup fails, allow desktop camera access, close other camera apps, and try another index with `--camera 1`. If the model cannot be found, check that `models/pose_landmarker_lite.task` exists in the checkout. Squat footage is not recorded unless you explicitly add `--record`.
