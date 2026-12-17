"""Create a local workout CSV only after the first completed rep."""
import csv
from datetime import datetime
from pathlib import Path
from uuid import uuid4


class WorkoutCSVLogger:
    def __init__(self, directory):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = Path(directory) / f"bicep_curl_{stamp}_{uuid4().hex[:8]}.csv"
        self._columns = None

    def log_rep(self, rep_number, arm, metrics):
        row = {"rep_number": rep_number, "arm": arm, **metrics}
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
