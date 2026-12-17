
## Current desktop regression checks

Run `python -m unittest discover -s tests -v` after installing the pinned requirements. Synthetic data checks state transitions, and a real model smoke test confirms the bundled model can process a blank frame. Automated checks do not establish exercise recognition accuracy.

### Before a live demo

- For curl and push-up, complete two full reps and one partial rep. Confirm only the full reps count. Obscure a tracked joint midway and confirm the app does not finish that rep when tracking returns.
- For squat, complete calibration, stand upright, perform a shallow attempt and two target-depth reps, then press R to recalibrate.
- Verify the curl CSV has one row per completed rep. Repeat squat with and without `--record` and check that the MP4 is only created when requested. Press Q and confirm the camera releases each time.
