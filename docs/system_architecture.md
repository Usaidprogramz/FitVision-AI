# FitVision-AI architecture

## Desktop workflow

The command dispatcher in `src/__main__.py` opens the optional Tk dashboard or runs an exercise directly. The dashboard reads local summaries without initializing a webcam. Starting a workout hides it until the OpenCV window exits and releases the camera.

## Frame processing

1. The shared runner in `src/common/workout.py` owns the camera, MediaPipe tracker, set timer, keyboard controls and optional MP4 writer.
2. The tracker runs the bundled Pose Landmarker Lite model with strictly increasing video timestamps. The exercise session examines unmirrored landmarks and returns a `Reading` with current reps, side, joint angle, phase, feedback and any completed-rep measurements.
3. Each mode maintains its own movement rules. A tracking interruption cancels the pending motion. Squat thresholds stay tied to the calibrated leg. Pausing also clears the pending motion and suspends the set clock, inference and video writes.
4. The renderer mirrors the camera preview and places the status panel beside it. Only squat mode can write a video, and the user must opt in.

## Workout history

A log is created on the first completed rep. Curl and push-up resets start a new file on the next completed rep. Squat recalibration keeps the existing file and count. The dashboard reads these files on startup, after a workout and when its filter changes. It skips incomplete or malformed logs and recognizes earlier curl files without target or timing columns.

The dashboard summarizes one local installation. It does not separate individual users. The chart groups sets by their local start date. Report exports include all matching dates and never overwrite an existing file.
