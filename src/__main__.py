"""Command-line entry point for FitVision-AI."""
import argparse

from .common.config import LOG_DIRECTORY
from .common.csv_logger import EXERCISES


def start_exercise(mode, camera_index, *, goal=0, save=True, record=False):
    if mode == "curl":
        from .exercises.bicep_curl.bicep_curl import run_bicep_curl as run
    elif mode == "push-up":
        from .exercises.push_up.main import main as run
    elif mode == "squat":
        from .exercises.squat.pose_detection import run_squat as run
    else:
        raise ValueError("Unknown exercise.")
    options = {"goal": goal, "log_directory": LOG_DIRECTORY if save else None}
    if mode == "squat":
        options["record"] = record
    return run(camera_index, **options)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the FitVision-AI desktop dashboard or webcam tracker.")
    parser.add_argument("exercise", choices=(*EXERCISES, "dashboard"), nargs="?", default="curl")
    parser.add_argument("--camera", type=int, default=0, help="Webcam device index (default: 0).")
    parser.add_argument("--goal", type=int, help="Reps per set, 1-999 (0 turns the target off).")
    parser.add_argument("--no-log", action="store_true", help="Do not save workout CSV files.")
    parser.add_argument("--record", action="store_true", help="Save a local squat video (off by default).")
    args = parser.parse_args(argv)
    if args.camera < 0:
        parser.error("--camera must be non-negative")
    if args.goal is not None and not 0 <= args.goal <= 999:
        parser.error("--goal must be from 0 to 999")
    if args.record and args.exercise != "squat":
        parser.error("--record is only supported for squat")

    try:
        if args.exercise == "dashboard":
            from .dashboard import launch
            launch(start_exercise, args.camera, 10 if args.goal is None else args.goal, not args.no_log)
        else:
            start_exercise(args.exercise, args.camera, goal=args.goal or 0, save=not args.no_log, record=args.record)
    except ImportError as error:
        parser.exit(1, f"FitVision could not load a dependency: {error}\n"
                       "Install dependencies with: python -m pip install -r requirements.txt\n")
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"FitVision: {error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "\nFitVision stopped.\n")


if __name__ == "__main__":
    main()
