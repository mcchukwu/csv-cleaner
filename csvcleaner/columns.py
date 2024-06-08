from __future__ import annotations

from dataclasses import dataclass

from .errors import UsageError
from .inspect import value_at
from .models import Table

SAMPLE_LIMIT = 5


@dataclass(frozen=True)
class ColumnStats:
    column: str
    filled: int
    missing: int
    distinct: int


def find_column(table: Table, name: str) -> int:
    wanted = name.strip().casefold()
    for index, header in enumerate(table.headers):
        if header.strip().casefold() == wanted:
            return index
    raise UsageError(f"no such column: {name}")


def value_counts(table: Table, index: int) -> tuple[tuple[str, int], ...]:
    counts: dict[str, int] = {}
    for row in table.rows:
        value = value_at(row, index)
        counts[value] = counts.get(value, 0) + 1
    return tuple(counts.items())


def column_stats(table: Table, index: int) -> ColumnStats:
    filled = 0
    missing = 0
    distinct: set[str] = set()
    for row in table.rows:
        value = value_at(row, index).strip()
        if value:
            filled += 1
            distinct.add(value)
        else:
            missing += 1
    return ColumnStats(
        column=table.headers[index].strip(),
        filled=filled,
        missing=missing,
        distinct=len(distinct),
    )


def all_column_stats(table: Table) -> tuple[ColumnStats, ...]:
    return tuple(
        column_stats(table, index)
        for index in range(len(table.headers))
    )


def print_column_stats(table: Table) -> None:
    print("Column stats")
    for stats in all_column_stats(table):
        print(
            f"  {stats.column!r}: filled {stats.filled}, "
            f"missing {stats.missing}, distinct {stats.distinct}"
        )


def print_column_values(
    table: Table,
    index: int,
    limit: int = SAMPLE_LIMIT,
) -> None:
    counts = value_counts(table, index)
    name = table.headers[index].strip()
    print(f"Column {name!r}")
    print(f"  {len(counts)} distinct values")
    for value, count in counts[:limit]:
        print(f"  {value!r}: {count}")

    remaining = len(counts) - limit
    if remaining > 0:
        label = "value" if remaining == 1 else "values"
        print(f"  ... {remaining} more distinct {label}")
