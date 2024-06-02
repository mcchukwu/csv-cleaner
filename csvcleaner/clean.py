from __future__ import annotations

import csv
from pathlib import Path

from .models import Table


def trim_table(table: Table) -> Table:
    headers = tuple(header.strip() for header in table.headers)
    rows = tuple(
        tuple(value.strip() for value in row)
        for row in table.rows
    )
    return Table(path=table.path, headers=headers, rows=rows)


def write_table(table: Table, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(table.headers)
        writer.writerows(table.rows)


def count_changed_rows(original: Table, cleaned: Table) -> int:
    return sum(
        1
        for before, after in zip(original.rows, cleaned.rows)
        if before != after
    )
