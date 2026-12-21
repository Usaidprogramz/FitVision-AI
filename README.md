# FitVision-AI

FitVision-AI is a desktop computer-vision prototype for tracking **bicep curls, push-ups, and squats**. It uses the included MediaPipe Pose Landmarker model and an OpenCV webcam window. Choose an exercise at launch; this version does not automatically switch exercises.

## Setup

Use **Python 3.12** with a fresh virtual environment. On Windows, from the repository folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src curl
```

On Linux/macOS, create the environment with `python3.12 -m venv .venv` and use `.venv/bin/python` in place of the Windows Python path. Use a desktop session and grant webcam access. Keep the bundled `models/pose_landmarker_lite.task` file in place.

## Modes

| Command | How to use it |
| --- | --- |
| `python -m src curl` | Keep a shoulder, elbow and wrist visible. Start extended, curl, then extend again. Completed reps are saved to a local CSV in `data/workout_logs/`. If the torso is not visible, the combined form score is left blank. |
| `python -m src push-up` | Set the camera side-on with your whole body visible. Start at the top, lower, then push back up. Press **R** to reset. |
| `python -m src squat` | Set the camera side-on. Stand upright for the first calibration step, then perform slow squats as prompted. Press **R** to recalibrate without clearing completed reps. The timer pauses when the calibrated leg is out of view. Add `--record` only if you want a local MP4 in `recordings/`. |

Use the virtual environment's Python for all commands. Press **Q** or **Esc** to quit. If the default webcam does not open, close other camera apps, check system permissions, or try `--camera 1`. If the webcam stops sending frames, the app reports it and releases the device. The older command `python src/pose_detection.py` still launches curl mode.

The software gives approximate, camera-based feedback, not a medical or coaching assessment. It does not upload camera footage. Only the optional squat recording saves video.

## Verification

Run `python -m unittest discover -s tests -v` with the dependencies installed. The suite uses synthetic landmark sequences, a mocked webcam/window, and a real inference pass with the bundled model. A physical-camera check is still needed for each exercise before a demo; see [testing and evaluation](docs/testing_and_evaluation.md).
