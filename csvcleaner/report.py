from __future__ import annotations

from dataclasses import dataclass

from .duplicates import find_duplicates
from .models import Table


@dataclass(frozen=True)
class Summary:
    rows: int
    duplicates: int
    invalid: int
    changed: int


def summarise(table: Table, *, invalid: int = 0, changed: int = 0) -> Summary:
    groups = find_duplicates(table)
    duplicates = sum(len(group.records) - 1 for group in groups)
    return Summary(
        rows=table.row_count,
        duplicates=duplicates,
        invalid=invalid,
        changed=changed,
    )


def print_summary(summary: Summary) -> None:
    print("Summary")
    print(f"  rows processed: {summary.rows}")
    print(f"  duplicates found: {summary.duplicates}")
    print(f"  invalid rows: {summary.invalid}")
    print(f"  rows changed: {summary.changed}")
