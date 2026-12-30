"""Local, per-set CSV logs. Older curl logs remain readable."""
import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from .config import LOG_DIRECTORY

EXERCISES = {"curl": "Bicep curl", "push-up": "Push-up", "squat": "Squat"}
PREFIXES = {"curl": "bicep_curl", "push-up": "push_up", "squat": "squat"}


class WorkoutCSVLogger:
    def __init__(self, directory, exercise="curl"):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = Path(directory) / f"{PREFIXES[exercise]}_{stamp}_{uuid4().hex[:8]}.csv"
        self._side_field = "arm" if exercise == "curl" else "side"
        self._columns = None

    def log_rep(self, rep_number, arm, metrics):
        row = {"rep_number": rep_number, self._side_field: arm, **metrics}
        if self._columns is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("x", encoding="utf-8", newline="") as output:
                writer = csv.DictWriter(output, fieldnames=list(row))
                writer.writeheader()
                writer.writerow(row)
            self._columns = list(row)
        else:
            with self.path.open("a", encoding="utf-8", newline="") as output:
                csv.DictWriter(output, fieldnames=self._columns).writerow(row)


@dataclass(frozen=True)
class SetSummary:
    started: datetime
    exercise: str
    reps: int
    goal: int | None
    seconds: int | None
    path: Path


def read_history(directory=LOG_DIRECTORY):
    """Read only known workout files. Keep bad or interrupted logs out of totals."""
    history, skipped = [], 0
    for path in Path(directory).glob("*.csv"):
        mode = next((m for m, prefix in PREFIXES.items() if path.name.startswith(prefix + "_")), None)
        if mode is None or path.is_symlink():
            continue
        try:
            stamp = path.stem[len(PREFIXES[mode]) + 1:][:15]
            started = datetime.strptime(stamp, "%Y%m%d_%H%M%S")
            with path.open(newline="", encoding="utf-8-sig") as source:
                last = None
                for number, row in enumerate(csv.DictReader(source, strict=True), 1):
                    if int(row["rep_number"]) != number or None in row.values():
                        raise ValueError("Incomplete workout row")
                    last = row
            if last is None:
                raise ValueError("No repetitions")
            goal = int(last.get("goal") or 0)
            seconds = round(float(last["elapsed_seconds"])) if last.get("elapsed_seconds") else None
            if not 0 <= goal <= 999 or (seconds is not None and seconds < 0):
                raise ValueError("Invalid workout totals")
            history.append(SetSummary(started, mode, number, goal or None, seconds, path))
        except (OSError, csv.Error, KeyError, TypeError, ValueError, OverflowError):
            skipped += 1
    return sorted(history, key=lambda item: item.started, reverse=True), skipped


def export_summary(path, history):
    """Export only the displayed sets. Avoid overwriting source logs or other reports."""
    with Path(path).open("x", encoding="utf-8-sig", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["Started (local)", "Exercise", "Reps", "Goal", "Goal reached", "Seconds to last rep"])
        for item in history:
            hit = ("Yes" if item.reps >= item.goal else "No") if item.goal else ""
            writer.writerow([item.started.isoformat(sep=" "), EXERCISES[item.exercise], item.reps,
                             item.goal, hit, item.seconds])
