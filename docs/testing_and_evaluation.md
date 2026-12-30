# Testing and evaluation

Run `python -m unittest discover -s tests -v` in the installed environment.
The tests cover geometry, complete and partial movements, tracking loss, failed
camera startup and frame reads, each exercise loop, pause and reset behavior,
CSV files for all three modes, old logs, filtered exports and a playable opt-in squat MP4.
The dashboard test runs with a desktop display and skips on headless Linux. They use synthetic landmarks, simulated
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

## Check the dashboard

1. Open `python -m src dashboard`. Verify that the camera stays off until **Start workout**.
2. Set a target of 2. Pause halfway through an attempt and resume. The timer should exclude the pause and the interrupted rep should not count. Complete three full reps. The target should be marked reached, with 3 reps displayed.
3. Press **R** in curl or push-up mode. Complete one rep and press **Q**. With saving enabled, confirm the two sets contain 3 and 1 reps respectively. In squat mode **R** starts calibration while preserving completed reps.
4. Filter by the exercise and export the summary. Check the exercise, counts and targets. The table and export cover all matching dates, while the chart covers seven days.
5. Turn off history and recording, finish a short workout and confirm no new CSV or MP4 was created.
