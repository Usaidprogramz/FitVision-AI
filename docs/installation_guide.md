# Installation and launch

Use Python 3.12, the repository's `requirements.txt` and the bundled `models/pose_landmarker_lite.task` file. Keep a single OpenCV package in the environment.

## Windows

Follow the [Windows setup instructions](../README.md#start-on-windows) from the repository root. The launcher uses `.venv\Scripts\python.exe` and works without activating PowerShell scripts. If you already use a different virtual environment, activate it and run `python -m src dashboard`.

## Linux and macOS

Use a graphical desktop and a Python 3.12 build with Tk support.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m src dashboard
```

## Troubleshooting

- Run `python -m tkinter` to check that Tk opens a window. If missing, install Tk for your Python build or run a direct exercise command such as `python -m src curl`.
- If installation cannot find a package, check `python --version` and confirm the terminal is using the project environment.
- If the camera cannot open, close other camera apps, allow desktop camera access and try camera index 1. The app releases the camera on exit or failed frame reads.
- If a log cannot be written, the counter keeps running and shows a warning. Check that the project folder is writable before starting another workout.
- For other options, run `python -m src --help`. Use **Q** or **Esc** in the live window to finish.
