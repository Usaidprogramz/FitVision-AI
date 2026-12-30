"""Cross-mode regression tests without a physical webcam or personal workout data."""
import csv
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from src.__main__ import main
from src.common.camera import show_frame
from src.common.csv_logger import WorkoutCSVLogger, export_summary, read_history
from src.common.drawing import draw_status
from src.common.workout import Reading, SetClock
from src.exercises.bicep_curl.bicep_curl import CurlSession
from src.exercises.push_up.main import main as run_push_up
from src.exercises.squat.pose_detection import SquatSession, run_squat


def points(positions):
    result = [SimpleNamespace(x=0, y=0, visibility=0) for _ in range(33)]
    for i, (x, y) in positions.items():
        result[i] = SimpleNamespace(x=x, y=y, visibility=.95)
    return result


def limb(angle, indices):
    theta = math.radians(angle)
    return points(dict(zip(indices, [(.5, .3), (.5, .5), (.5 + .18 * math.sin(theta), .5 - .18 * math.cos(theta))])))


def push_pose(lowered):
    upper = {13: (.34, .4), 15: (.34, .57)} if lowered else {13: (.2, .55), 15: (.2, .7)}
    return points({11: (.2, .4), 23: (.4, .4), 25: (.6, .4), 27: (.8, .4)} | upper)


class WorkoutTests(unittest.TestCase):
    def setUp(self):
        self.logs = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def webcam(self, poses, keys):
        self.camera = self.enterContext(patch("cv2.VideoCapture")).return_value
        self.camera.isOpened.return_value = True
        self.camera.read.side_effect = lambda: (True, np.zeros((120, 120, 3), np.uint8))
        self.tracker = self.enterContext(patch("src.common.workout.PoseTracker")).return_value.__enter__.return_value
        self.tracker.detect.side_effect = poses
        self.render = self.enterContext(patch("src.common.workout.draw_status"))
        self.enterContext(patch("src.common.workout.show_frame", side_effect=list(map(ord, keys))))
        self.enterContext(patch("cv2.destroyAllWindows"))

    def test_paused_time_is_excluded(self):
        with patch("src.common.workout.time.monotonic", side_effect=[25, 30, 100, 103]):
            clock = SetClock()
            clock.toggle()
            self.assertEqual(clock.elapsed, 5)
            clock.toggle()
            self.assertEqual(clock.elapsed, 8)

    def test_pause_cannot_complete_an_interrupted_push_up(self):
        top, down = push_pose(False), push_pose(True)
        self.webcam([top, down, top, down, top], "x x xxq")
        run_push_up(goal=1, log_directory=self.logs)
        self.assertEqual(self.tracker.detect.call_count, 5)
        frames = self.render.call_args_list
        self.assertEqual([x.args[2].reps for x in frames], [0, 0, 0, 0, 0, 0, 1])
        self.assertTrue(frames[2].kwargs["paused"])
        self.assertFalse(frames[4].kwargs["paused"])
        records, skipped = read_history(self.logs)
        self.assertEqual((len(records), skipped, records[0].goal, records[0].reps), (1, 0, 1, 1))
        self.camera.release.assert_called_once()

    def test_reset_starts_separate_push_up_log_and_goal_does_not_stop_count(self):
        top, down = push_pose(False), push_pose(True)
        self.webcam([top, down, top, top, down, top, down, top], "xxrxxxxq")
        run_push_up(goal=1, log_directory=self.logs)
        records, skipped = read_history(self.logs)
        self.assertEqual(skipped, 0)
        self.assertEqual(sorted(r.reps for r in records), [1, 2])
        self.assertEqual(len({r.path for r in records}), 2)

    def test_no_log_keeps_completed_reps_off_disk(self):
        self.webcam([push_pose(False), push_pose(True), push_pose(False)], "xxq")
        with patch("src.__main__.LOG_DIRECTORY", self.logs):
            main(["push-up", "--no-log"])
        self.assertEqual(self.render.call_args.args[2].reps, 1)
        self.assertEqual(list(self.logs.iterdir()), [])

    def test_write_failure_keeps_camera_and_count_working(self):
        self.webcam([push_pose(False), push_pose(True), push_pose(False)], "xxq")
        with patch.object(WorkoutCSVLogger, "log_rep", side_effect=PermissionError):
            result = run_push_up(log_directory=self.logs)
        self.assertIn("1 completed rep", result)
        self.assertTrue(self.render.call_args.kwargs["log_error"])
        self.camera.release.assert_called_once()

    def test_squat_log_includes_measured_depth_and_keeps_count_on_recalibration(self):
        # Include calibration, one full rep, then R and the first new sample.
        angles = [175] * 32 + [80] * 85 + [175] * 12 + [85] * 12 + [175] * 12
        self.webcam([limb(a, (23, 25, 27)) for a in angles], "x" * (len(angles) - 2) + "rq")
        with patch("src.common.workout.time.monotonic", side_effect=(i / 10 for i in range(500))):
            run_squat(log_directory=self.logs, goal=5)
        result = self.render.call_args.args[2]
        self.assertEqual((result.reps, result.phase), (1, "Calibrate"))
        log, = self.logs.glob("squat_*.csv")
        with log.open(newline="", encoding="utf-8") as source:
            row, = csv.DictReader(source)
        self.assertEqual((row["side"], row["goal"]), ("left", "5"))
        self.assertAlmostEqual(float(row["minimum_knee_angle"]), 85)
        self.assertAlmostEqual(float(row["depth_threshold"]), 90)

    def test_squat_recording_omits_paused_frames(self):
        self.webcam([[], []], " x q")
        self.camera.get.return_value = 15
        with patch("cv2.VideoWriter") as writer:
            run_squat(record=True, recording_directory=self.logs, log_directory=None)
        self.assertEqual(writer.return_value.write.call_count, 2)
        writer.return_value.release.assert_called_once()

    def test_interrupt_clears_partial_curl_and_squat_without_losing_count(self):
        frame = (200, 200, 3)
        curl = CurlSession()
        for t, a in enumerate([170] * 10 + [40] * 10):
            curl.observe(limb(a, (11, 13, 15)), frame, t)
        self.assertTrue(curl.counter.is_tracking_rep)
        curl.interrupt()
        self.assertEqual(curl.observe(limb(175, (11, 13, 15)), frame, 30).reps, 0)
        squat = SquatSession(completed_reps=3)
        squat.thresholds = {"standing_threshold": 155, "bottom_threshold": 100, "depth_threshold": 90}
        squat.calibration_side = "left"
        for t, a in enumerate([175] * 6 + [85] * 6):
            squat.observe(limb(a, (23, 25, 27)), frame, t)
        self.assertTrue(squat.counter.reached_target_depth)
        squat.interrupt()
        self.assertEqual(squat.observe(limb(175, (23, 25, 27)), frame, 30).reps, 3)

    def test_history_reads_old_logs_skips_damage_and_exports_no_biometrics(self):
        old = WorkoutCSVLogger(self.logs)
        old.log_rep(1, "left", {"total_form_score": 81})
        new = WorkoutCSVLogger(self.logs, "squat")
        new.log_rep(1, "right", {"elapsed_seconds": 13.2, "goal": 3})
        (self.logs / "squat_20261220_120000_corrupt.csv").write_text("rep_number,side\n1\n")
        (self.logs / "notes.csv").write_text("personal,notes")
        history, skipped = read_history(self.logs)
        self.assertEqual((len(history), skipped), (2, 1))
        self.assertIsNone(next(s for s in history if s.exercise == "curl").seconds)
        target = self.logs / "report.csv"
        export_summary(target, [s for s in history if s.exercise == "squat"])
        with target.open(encoding="utf-8-sig") as source:
            row, = csv.DictReader(source)
        self.assertEqual((row["Exercise"], row["Reps"], row["Goal reached"]), ("Squat", "1", "No"))
        self.assertNotIn("side", row)
        with self.assertRaises(FileExistsError):
            export_summary(old.path, history)
        self.assertEqual(read_history(self.logs)[1], 1)

    def test_panel_leaves_camera_pixels_intact_and_hides_them_on_pause(self):
        frame = np.full((480, 640, 3), 200, np.uint8)
        reading = Reading(6, "left", 88, "Ready", "Ready")
        for paused in (True, False):
            image = draw_status(frame, "curl", reading, goal=5, elapsed=61, paused=paused,
                                logging=True, log_error=False, recording=False)
            self.assertEqual(image.shape, (520, 960, 3))
            self.assertEqual(np.array_equal(image[20:500, :640], frame), not paused)

    def test_title_bar_close_finishes_workout(self):
        with patch.dict(os.environ, {"DISPLAY":"fit-test"}), patch("cv2.imshow"), \
             patch("cv2.waitKey", return_value=-1), patch("cv2.currentUIFramework", return_value="WIN32"), \
             patch("cv2.getWindowProperty", return_value=-1):
            self.assertEqual(show_frame("test", np.zeros((100, 100, 3), np.uint8)), 27)

    def test_reject_bad_goals_without_opening_a_camera(self):
        with patch("cv2.VideoCapture") as capture, patch("sys.stderr"):
            for value in ["-1", "1000", "abc"]:
                with self.assertRaises(SystemExit):
                    main(["curl", "--goal", value])
            capture.assert_not_called()


@unittest.skipUnless(os.environ.get("DISPLAY") or sys.platform in ("darwin", "win32"), "Requires desktop Tk")
class DashboardTests(unittest.TestCase):
    def test_dashboard_selects_modes_and_filters_export_without_starting_a_camera(self):
        from src.dashboard import Dashboard, tk
        root = tk.Tk()
        self.addCleanup(root.destroy)
        runner = Mock(return_value="Finished")
        with tempfile.TemporaryDirectory() as folder:
            for mode in ("curl", "squat"):
                WorkoutCSVLogger(folder, mode).log_rep(1, "left", {"elapsed_seconds": 15, "goal": 1})
            with patch("src.dashboard.read_history", side_effect=lambda: read_history(folder)):
                app = Dashboard(root, runner)
                root.update()
                runner.assert_not_called()
                self.assertEqual(len(app.table.get_children()), 2)
                app.select("squat")
                app.record.set(True)
                app.select("push-up")
                self.assertFalse(app.record.get())
                app.goal.set("12")
                app.camera.set("1")
                app.start_button.invoke()
                runner.assert_called_once_with("push-up", 1, goal=12, save=True, record=False)
                app.filter.set("Squat")
                app.refresh()
                self.assertEqual(len(app.table.get_children()), 1)
                target = Path(folder) / "summary.csv"
                with patch("src.dashboard.filedialog.asksaveasfilename", return_value=str(target)):
                    app.export()
                self.assertIn("Squat", target.read_text())
                self.assertNotIn("Bicep curl", target.read_text())
