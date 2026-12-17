"""Command-line entry point for FitVision-AI."""
import argparse


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run a FitVision-AI desktop webcam demo.")
    parser.add_argument("exercise", choices=("curl", "push-up", "squat"), nargs="?", default="curl")
    parser.add_argument("--camera", type=int, default=0, help="Webcam device index (default: 0).")
    parser.add_argument("--record", action="store_true", help="Save a local squat video (off by default).")
    args = parser.parse_args(argv)
    if args.camera < 0:
        parser.error("--camera must be non-negative")
    if args.record and args.exercise != "squat":
        parser.error("--record is only supported for squat")

    try:
        if args.exercise == "curl":
            from .exercises.bicep_curl.bicep_curl import run_bicep_curl
            run_bicep_curl(args.camera)
        elif args.exercise == "push-up":
            from .exercises.push_up.main import main as run_push_up
            run_push_up(args.camera)
        else:
            from .exercises.squat.pose_detection import run_squat
            run_squat(args.camera, record=args.record)
    except ImportError as error:
        parser.exit(1, f"FitVision could not load a dependency: {error}\n"
                       "Install dependencies with: python -m pip install -r requirements.txt\n")
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"FitVision: {error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "\nFitVision stopped.\n")


if __name__ == "__main__":
    main()
