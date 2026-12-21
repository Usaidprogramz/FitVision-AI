# Testing and evaluation

Run `python -m unittest discover -s tests -v` in the installed environment.
The tests cover geometry, complete and partial movements, tracking loss, failed
camera startup and frame reads, the CLI loop for each mode, local curl CSV
output, and a playable opt-in squat MP4. They use synthetic landmarks, simulated
webcam/window calls, and real inference with the bundled model. These checks do
not establish accuracy on a physical camera or validate the form score.

## Rehearse before presenting

Use a clear, front-lit room, keep only one participant in view, and record only
if a participant has given permission. You do not need recording to measure counts.

1. **Curl:** do two full reps, a partial rep, and one rep interrupted by briefly
   hiding the tracked arm. Expected: two counted reps, with two rows in the CSV.
2. **Push-up:** place the camera side-on with your full body in view. Do two full
   reps, one partial, and one interrupted by moving out of view. Expected: two.
3. **Squat:** calibrate while visible from the side, then do two target-depth
   reps and one shallow attempt. Expected: two. Press **R** and confirm the count
   remains while a new calibration starts. Recording is off unless requested.

For your thesis, log each attempt with exercise, camera position, lighting,
expected count, observed count, and notes on false counts or misses. Keep
counting accuracy, feedback quality, and runtime separate. A successful software
test should not be reported as a real-world accuracy measurement.
