# FitVision-AI project overview

FitVision-AI is a local desktop application that counts repetitions in
**bicep curls, push-ups, and squats**. The user selects an exercise from the desktop dashboard or the command line.
The app does not automatically classify exercises, and it does not include a
web/mobile app, database, or lunge mode.

## How it works

1. OpenCV reads frames from the webcam.
2. The bundled pretrained MediaPipe Pose Landmarker Lite model estimates body landmarks.
3. FitVision checks that the required joints are visible, then computes 2D joint angles.
4. Exercise-specific state rules decide when a full movement has completed.
5. The workout window shows reps, the current movement phase, elapsed time and an optional goal.
6. Completed reps for all three modes are saved to local CSV files unless saving is off.
   The dashboard displays saved sets and a weekly chart. Squat video requires explicit opt-in.

Curls require extension, flexion, and return to extension. Push-ups require a full
top-to-bottom-to-top cycle in a side view with the shoulder, elbow, wrist, hip,
knee, and ankle visible. Squats use an upright and bent-knee calibration on one
leg; recalibration can switch sides without losing completed reps. Tracking loss
cancels an unfinished rep in every mode.

## What is and isn't measured

The project uses a pretrained pose model, not a newly trained model. The contribution
is the exercise rules, calibration, feedback, and evaluation. The 2D cues are affected
by camera angle, lighting, and occlusion, and are not professional form or medical
assessments. The curl score is a heuristic, not an accuracy percentage.

See [testing and evaluation](testing_and_evaluation.md) for the difference between
software regression tests and measured real-world performance.
