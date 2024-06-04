from __future__ import annotations

import csv
from pathlib import Path

from .errors import UsageError
from .models import Table


def trim_table(table: Table) -> Table:
    headers = tuple(header.strip() for header in table.headers)
    rows = tuple(
        tuple(value.strip() for value in row)
        for row in table.rows
    )
    return Table(path=table.path, headers=headers, rows=rows)


def write_table(table: Table, path: Path) -> None:
    try:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(table.headers)
            writer.writerows(table.rows)
    except IsADirectoryError as exc:
        raise UsageError(f"not a file: {path}") from exc
    except FileNotFoundError as exc:
        raise UsageError(
            f"output directory does not exist: {path.parent}"
        ) from exc
    except OSError as exc:
        raise UsageError(f"cannot write {path}: {exc.strerror or exc}") from exc


def count_changed_rows(original: Table, cleaned: Table) -> int:
    return sum(
        1
        for before, after in zip(original.rows, cleaned.rows)
        if before != after
    )
