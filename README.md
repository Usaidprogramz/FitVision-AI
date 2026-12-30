# FitVision-AI

Count **bicep curls, push-ups and squats** on a desktop webcam. Choose the exercise, set a rep target and follow the live joint angles and movement cues. The dashboard uses your local CSV files to show recent activity and export a workout summary.

![FitVision desktop launcher showing squat setup, a weekly chart and saved sets](docs/workout-dashboard.png)

*Dashboard preview with fictional workout data. A fresh installation starts with an empty history.*

## Start on Windows

Already using this project with Python 3.12 and the dependencies installed? Double-click **Start-FitVision.cmd** in the repository root, or run the following command in the activated environment.

```powershell
python -m src dashboard
```

For a fresh checkout, open PowerShell in the project folder and run these commands.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src dashboard
```

Use the desktop Python installer with Tcl/Tk support. The launcher expects the local environment to be named `.venv`. The [installation guide](docs/installation_guide.md) also covers macOS, Linux and camera issues.

## Run a workout

1. Select an exercise. Use camera index **0** for the default webcam. Set a target from 1 to 999 reps or choose **0** for an open set. The target is a visual marker, so extra reps still count.
2. Review the local saving options. **Start workout** opens the webcam. Only one person should be in view.
3. Follow the cues in the side panel. Finish with **Q** or **Esc** to release the camera and return to the dashboard.
4. Filter history by exercise. The chart covers the last seven local calendar days. **Export CSV** saves a summary of all dates matching the filter to a new file.

| Exercise | Direct command | What counts |
| --- | --- | --- |
| Bicep curl | `python -m src curl --goal 10` | Keep a shoulder, elbow and wrist visible. Extend, curl and return to extension on the same arm. |
| Push-up | `python -m src push-up --goal 8` | Show your whole body from the side. Begin at the top, lower, then return to the top. |
| Squat | `python -m src squat --goal 12` | Stand side-on for three visible seconds, then perform slow squats for eight visible seconds. After calibration, a rep starts upright, reaches the target depth and returns upright. |

| Live key | Action |
| --- | --- |
| Space | Pause or resume. The timer, pose analysis and video writing stop. The preview is hidden and the camera stays open. A partial rep is discarded. |
| R | Start a fresh curl or push-up set and keep the earlier log. In squat mode, recalibrate without clearing completed reps. |
| Q or Esc | Finish and release the webcam. |

The direct commands still default to open sets, and `python -m src` or `python src/pose_detection.py` still starts curls. Change cameras with `--camera 1`. The dashboard defaults to a target of 10.

## Local files and privacy

- The included MediaPipe Pose Landmarker Lite model runs locally. The app does not upload webcam footage.
- Each exercise writes one CSV row per completed rep under `data/workout_logs/`. No file is created for a set with zero reps. Clear **Save rep history locally** or add `--no-log` to skip these files.
- Earlier curl logs still appear. A dash means the value was unavailable. **To last rep** measures elapsed time through the last saved rep, including setup and calibration but excluding explicit pauses. It does not include time spent in the window afterward.
- Squat video recording is a separate opt-in setting. Enable **Record squat video** or add `--record` to the squat command to save a local MP4 in `recordings/`. Obtain permission before recording anyone. Recording resets to off when returning to the dashboard.

## Verification and limits

Run `python -m unittest discover -s tests -v` in the installed environment. The [testing guide](docs/testing_and_evaluation.md) covers physical-camera checks.

The user chooses the exercise. The model estimates body landmarks, and [exercise rules](docs/exercise_logic.md) use 2D angles to count reps. Camera placement, light and occlusion affect results. Curl form scores are experimental and are left blank when torso data is unavailable. The cues do not establish exercise safety or medical suitability.
