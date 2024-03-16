from __future__ import annotations

import csv
from pathlib import Path

from .models import Table


class EmptyFileError(Exception):
    """Raised when a CSV file has no header row."""


def read_table(path: Path) -> Table:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        try:
            headers = next(reader)
        except StopIteration as exc:
            raise EmptyFileError(f"{path} is empty") from exc
        rows = [tuple(row) for row in reader if row]
    return Table(path=path, headers=tuple(headers), rows=tuple(rows))
