import csv
import math
import os

import cv2
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from src.__main__ import main
from src.common.camera import CameraError, show_frame
from src.common.angle_calculation import ExponentialMovingAverage, calculate_angle
from src.common.csv_logger import WorkoutCSVLogger
from src.common.pose_tracker import PoseTracker
from src.exercises.bicep_curl.arm_selector import select_visible_arm
from src.exercises.bicep_curl.posture_feedback import FormAnalyzer
from src.exercises.bicep_curl.rep_counter import BicepCurlRepCounter
from src.exercises.push_up.angle import measure_sides
from src.exercises.push_up.counter import PushUpCounter
from src.exercises.squat.calibration import SquatCalibration
from src.exercises.squat.rep_counter import SquatCounter
from src.exercises.squat.pose_detection import SquatSession, run_squat
from src.exercises.bicep_curl.bicep_curl import run_bicep_curl


def landmarks_with(points):
    landmarks = [SimpleNamespace(x=0, y=0, visibility=0.0) for _ in range(33)]
    for index, (x, y, visibility) in points.items():
        landmarks[index] = SimpleNamespace(x=x, y=y, visibility=visibility)
    return landmarks


class GeometryTests(unittest.TestCase):
    def test_angle_and_degenerate_inputs(self):
        self.assertAlmostEqual(calculate_angle((0, 1), (0, 0), (1, 0)), 90)
        self.assertIsNone(calculate_angle((0, 0), (0, 0), (1, 0)))
        self.assertIsNone(calculate_angle((float("nan"), 0), (0, 0), (1, 0)))

    def test_smoother_resets(self):
        ema = ExponentialMovingAverage(0.5)
        self.assertEqual(ema.update(100), 100)
        self.assertEqual(ema.update(80), 90)
        ema.reset()
        self.assertEqual(ema.update(140), 140)

    def test_curl_prefers_current_arm_and_rejects_offscreen_points(self):
        landmarks = landmarks_with({
            11: (.4, .2, .7), 13: (.4, .5, .7), 15: (.4, .7, .7),
            12: (.8, .2, .9), 14: (.8, .5, .9), 16: (.8, .7, .9),
        })
        self.assertEqual(select_visible_arm(landmarks, 640, 480).side, "right")
        self.assertEqual(select_visible_arm(landmarks, 640, 480, preferred="left").side, "left")
        landmarks[16].x = 1.1
        self.assertEqual(select_visible_arm(landmarks, 640, 480).side, "left")

    def test_push_up_accepts_left_side_when_right_is_occluded(self):
        landmarks = landmarks_with({
            11: (.2, .4, .9), 13: (.2, .55, .9), 15: (.2, .7, .9),
            23: (.4, .4, .9), 25: (.6, .4, .9), 27: (.8, .4, .9),
        })
        sides = measure_sides(landmarks, (480, 640, 3))
        self.assertEqual(set(sides), {"left"})
        self.assertEqual(sides["left"][:3], (180, 180, 0))


class RepTests(unittest.TestCase):
    def test_curl_counts_complete_cycle(self):
        counter = BicepCurlRepCounter()
        for t, angle in enumerate((160, 105, 60, 110)):
            self.assertIsNone(counter.update(angle, t))
        event = counter.update(160, 5)
        self.assertEqual((event.number, event.minimum_angle), (1, 60))

    def test_curl_tracking_loss_drops_pending_rep(self):
        counter = BicepCurlRepCounter()
        for t, angle in enumerate((160, 60, None, 160, 160)):
            self.assertIsNone(counter.update(angle, t))
        self.assertEqual(counter.repetitions, 0)

    def test_push_up_requires_complete_cycle_with_valid_form(self):
        counter = PushUpCounter()
        for elbow, hip, orientation in ((170, 170, 5), (60, 170, 5),
                                        (None, None, None), (170, 170, 5)):
            counter.update(elbow, hip, orientation)
        self.assertEqual(counter.count, 0)
        counter.update(60, 170, 5)
        self.assertEqual(counter.update(170, 170, 5), (1, "UP"))

    def test_squat_requires_initial_standing_and_target_depth(self):
        counter = SquatCounter()
        self.assertEqual(counter.update("BOTTOM", True), 0)
        self.assertEqual(counter.update("STANDING"), 0)
        counter.update("MOVING")
        self.assertEqual(counter.update("STANDING"), 0)
        counter.update("BOTTOM", True)
        self.assertEqual(counter.update("STANDING"), 1)
        counter.update("BOTTOM", True)
        counter.reset_pending_rep()
        self.assertEqual(counter.update("STANDING"), 1)

    def test_squat_calibration_rejects_flat_data(self):
        calibration = SquatCalibration()
        calibration.standing_angles = [175] * 10
        calibration.squat_angles = [175] * 10
        with self.assertRaises(ValueError):
            calibration.calculate_thresholds()
        calibration.squat_angles = [85] * 10
        thresholds = calibration.calculate_thresholds()
        self.assertGreater(thresholds["standing_threshold"], thresholds["bottom_threshold"])
        self.assertGreater(thresholds["bottom_threshold"], thresholds["depth_threshold"])

    def test_missing_torso_does_not_get_a_perfect_component_score(self):
        analyzer = FormAnalyzer()
        analyzer.update(60, (0, 0), (0, 1), None, .9)
        result = analyzer.finish_rep()
        self.assertIsNone(result["torso_score"])
        self.assertIsNone(result["total_form_score"])

    def test_csv_header_written_once_and_no_empty_session_file(self):
        with tempfile.TemporaryDirectory() as directory:
            logger = WorkoutCSVLogger(Path(directory) / "logs")
            self.assertFalse(logger.path.exists())
            logger.log_rep(1, "left", {"total_form_score": 92.5})
            logger.log_rep(2, "left", {"total_form_score": None})
            with logger.path.open(newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual([row["rep_number"] for row in rows], ["1", "2"])
            self.assertEqual(rows[1]["total_form_score"], "")


def curl_points(angle):
    theta = math.radians(angle)
    return landmarks_with({
        11: (.45, .30, .9), 13: (.45, .50, .9),
        15: (.45 + .16 * math.sin(theta), .50 - .16 * math.cos(theta), .9),
    })


def leg_points(angle, side="left"):
    theta = math.radians(angle)
    ids = (23, 25, 27) if side == "left" else (24, 26, 28)
    return landmarks_with(dict(zip(ids, [
        (.5, .30, .9), (.5, .50, .9), (.5 + .20 * math.sin(theta), .50 - .20 * math.cos(theta), .9)
    ])))


class WorkflowTests(unittest.TestCase):
    def test_squat_pauses_calibration_on_tracking_loss_and_restarts_on_new_side(self):
        session = SquatSession(completed_reps=3)
        frame = (480, 480, 3)
        for i in range(10):
            session.update(leg_points(175), frame, i / 10)
        elapsed = session.visible_seconds
        session.update([], frame, 1.0)
        session.update(leg_points(175), frame, 30)
        self.assertAlmostEqual(session.visible_seconds, elapsed)
        self.assertEqual(session.phase, "STANDING")
        session.update(leg_points(175, "right"), frame, 30.1)
        self.assertEqual(session.calibration_side, "right")
        self.assertEqual(len(session.calibration.standing_angles), 1)
        self.assertEqual(session.counter.rep_count, 3)

    def test_squat_full_session_counts_only_full_reps_and_rejects_other_leg(self):
        session = SquatSession()
        frame = (480, 480, 3)
        samples = [175] * 32 + [80] * 86 + [175] * 12 + [115] * 12 + [175] * 12
        for i, angle in enumerate(samples):
            session.update(leg_points(angle), frame, i / 10)
        self.assertIsNotNone(session.thresholds)
        self.assertEqual(session.counter.rep_count, 0)
        for i in range(12):
            session.update(leg_points(70), frame, 16 + i / 10)
        self.assertIn("calibrated leg", session.update(leg_points(175, "right"), frame, 17.3))
        for i in range(12):
            session.update(leg_points(175), frame, 18 + i / 10)
        self.assertEqual(session.counter.rep_count, 0)
        for i, angle in enumerate([84] * 12 + [175] * 12):
            session.update(leg_points(angle), frame, 20 + i / 10)
        self.assertEqual(session.counter.rep_count, 1)

    def test_push_up_loop_rejects_partial_and_interrupted_attempts_then_counts(self):
        basic = {11: (.2, .4, .9), 23: (.4, .4, .9), 25: (.6, .4, .9), 27: (.8, .4, .9)}
        top = landmarks_with(basic | {13: (.2, .55, .9), 15: (.2, .7, .9)})
        partial = landmarks_with(basic | {13: (.2, .55, .9), 15: (.30, .61, .9)})
        bottom = landmarks_with(basic | {13: (.34, .4, .9), 15: (.34, .57, .9)})
        poses = [top, partial, top, bottom, [], top, bottom, top]
        frame = np.zeros((240, 240, 3), np.uint8)
        with tempfile.TemporaryDirectory() as directory, patch("src.__main__.LOG_DIRECTORY", Path(directory)), \
             patch("cv2.VideoCapture") as cap, patch("src.common.workout.PoseTracker") as tracker, \
             patch("src.common.workout.draw_status") as status, \
             patch("src.common.workout.show_frame", side_effect=[0] * 7 + [ord("q")]), \
             patch("cv2.destroyAllWindows"):
            cap.return_value.isOpened.return_value = True
            cap.return_value.read.return_value = True, frame
            tracker.return_value.__enter__.return_value.detect.side_effect = poses
            main(["push-up"])
            self.assertEqual([call.args[2].reps for call in status.call_args_list], [0] * 7 + [1])
            log, = Path(directory).glob("push_up_*.csv")
            with log.open(newline="", encoding="utf-8") as source:
                row, = csv.DictReader(source)
            self.assertEqual(row["side"], "left")
            self.assertAlmostEqual(float(row["minimum_elbow_angle"]), 90)
            cap.return_value.release.assert_called_once()

    def test_curl_live_loop_logs_only_complete_uninterrupted_reps(self):
        frame = np.zeros((320, 320, 3), np.uint8)
        sequence = [curl_points(a) for a in [170] * 10 + [105] * 10 + [170] * 10 + [45] * 10]
        sequence += [[]]
        sequence += [curl_points(a) for a in [170] * 12 + [45] * 12 + [170] * 12]
        with tempfile.TemporaryDirectory() as directory, patch("cv2.VideoCapture") as cap, \
             patch("src.common.workout.PoseTracker") as tracker, \
             patch("src.common.workout.show_frame",
                   side_effect=[0] * (len(sequence) - 1) + [ord("q")]), patch("cv2.destroyAllWindows"):
            cap.return_value.isOpened.return_value = True
            cap.return_value.read.side_effect = [(True, frame.copy()) for _ in sequence]
            live = tracker.return_value.__enter__.return_value
            live.detect.side_effect = sequence
            run_bicep_curl(log_directory=directory)
            log, = Path(directory).glob("*.csv")
            with log.open(newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([row["rep_number"] for row in rows], ["1"])
            cap.return_value.release.assert_called_once()


class StartupTests(unittest.TestCase):
    def setUp(self):
        self.video_capture = cv2.VideoCapture
        self.enterContext(patch.dict(os.environ, {"DISPLAY": "fitvision-test-display"}))

    def test_real_model_inference(self):
        frame = np.zeros((150, 200, 3), dtype=np.uint8)
        with PoseTracker() as tracker:
            self.assertEqual(tracker.detect(frame), [])
            earlier = tracker.timestamp
            self.assertEqual(tracker.detect(frame), [])
            self.assertGreater(tracker.timestamp, earlier)

    def test_all_modes_process_a_frame_and_release_the_camera(self):
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        for mode in ("curl", "push-up", "squat"):
            with self.subTest(mode=mode), patch("cv2.VideoCapture") as open_camera, \
                 patch("cv2.imshow") as show, patch("cv2.waitKey", return_value=ord("q")), \
                 patch("cv2.destroyAllWindows"), patch("cv2.VideoWriter") as writer:
                camera = open_camera.return_value
                camera.isOpened.return_value = True
                camera.read.return_value = True, frame.copy()
                main([mode, "--camera", "2"])
                open_camera.assert_called_once_with(2)
                show.assert_called_once()
                camera.release.assert_called_once()
                writer.assert_not_called()

    def test_closed_camera_fails_cleanly_and_is_released(self):
        for mode in ("curl", "push-up", "squat"):
            with self.subTest(mode=mode), patch("cv2.VideoCapture") as open_camera, \
                 patch("cv2.destroyAllWindows"), patch("sys.stderr"):
                camera = open_camera.return_value
                camera.isOpened.return_value = False
                with self.assertRaises(SystemExit) as error:
                    main([mode])
                self.assertEqual(error.exception.code, 1)
                camera.release.assert_called_once()

    def test_camera_that_opens_but_never_reads_reports_failure_in_every_mode(self):
        for mode in ("curl", "push-up", "squat"):
            with self.subTest(mode=mode), patch("cv2.VideoCapture") as open_camera, \
                 patch("cv2.imshow") as show, patch("sys.stderr"):
                camera = open_camera.return_value
                camera.isOpened.return_value = True
                camera.read.return_value = True, np.zeros((0, 0, 3), dtype=np.uint8)
                with self.assertRaises(SystemExit) as error:
                    main([mode])
                self.assertEqual(error.exception.code, 1)
                self.assertEqual(camera.read.call_count, 3)
                camera.release.assert_called_once()
                show.assert_not_called()

    def test_headless_linux_display_failure_is_actionable(self):
        with patch("src.common.camera.sys.platform", "linux"), patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(CameraError, "desktop session"):
                show_frame("Test", np.zeros((48, 64, 3), dtype=np.uint8))

    def test_recorded_squat_is_playable_even_if_camera_frame_size_changes(self):
        frames = [np.zeros((120, 160, 3), np.uint8), np.zeros((144, 192, 3), np.uint8)]
        with tempfile.TemporaryDirectory() as directory, patch("cv2.VideoCapture") as cap, \
             patch("cv2.imshow"), patch("cv2.waitKey", side_effect=[0, ord("q")]), \
             patch("cv2.destroyAllWindows"):
            reader = cap.return_value
            reader.isOpened.return_value = True
            reader.get.return_value = 15.0
            reader.read.side_effect = [(True, frame) for frame in frames]
            original_capture = self.video_capture
            run_squat(record=True, recording_directory=directory)
            movie, = Path(directory).glob("*.mp4")
            video = original_capture(str(movie))
            try:
                images = [video.read(), video.read()]
            finally:
                video.release()
            self.assertEqual([frame.shape for ok, frame in images if ok], [(120, 160, 3)] * 2)
            reader.release.assert_called_once()

    def test_legacy_entrypoint_help(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run([sys.executable, "src/pose_detection.py", "--help"],
                                cwd=root, capture_output=True, text=True, check=True)
        self.assertIn("curl,push-up,squat", result.stdout)


if __name__ == "__main__":
    unittest.main()
