from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .models import Table


@dataclass(frozen=True)
class DuplicateGroup:
    row: tuple[str, ...]
    records: tuple[int, ...]


def find_duplicates(table: Table) -> tuple[DuplicateGroup, ...]:
    # Record numbers include the header, so the first data row is record 2.
    positions: dict[tuple[str, ...], list[int]] = defaultdict(list)
    for record, row in enumerate(table.rows, start=2):
        positions[row].append(record)
    return tuple(
        DuplicateGroup(row=row, records=tuple(records))
        for row, records in positions.items()
        if len(records) > 1
    )


def print_duplicates(table: Table) -> None:
    groups = find_duplicates(table)
    print("Duplicates")
    if not groups:
        print("  no duplicate records")
        return

    repeats = sum(len(group.records) - 1 for group in groups)
    label = "record" if repeats == 1 else "records"
    print(f"  {repeats} duplicate {label}")
    for group in groups:
        first = group.records[0]
        for record in group.records[1:]:
            print(f"  record {record} repeats record {first}")
