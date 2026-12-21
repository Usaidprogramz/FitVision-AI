# FitVision-AI architecture

```text
CLI: select exercise and camera
  -> OpenCV camera reader and desktop display
  -> MediaPipe Pose Landmarker Lite (one person, pretrained)
  -> visible 2D landmarks and joint geometry
  -> exercise-specific tracking, counting, and feedback
     -> overlay
     -> curl CSV on completed reps
     -> squat MP4 only with --record
```

Each exercise uses the shared camera checks and pose tracker. MediaPipe video
mode receives strictly increasing timestamps. Each exercise has its own state
logic so a dropped pose or change of tracked side cannot complete a pending rep.
Squat calibrates on one leg and does not reuse those thresholds on the other.
All processing and output files stay on the local machine; there is no HTTP API,
server, database, or user account in this release.
