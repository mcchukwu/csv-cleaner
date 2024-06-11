from __future__ import annotations

from dataclasses import dataclass

from .columns import (
    SAMPLE_LIMIT,
    all_column_stats,
    find_column,
    value_counts,
)
from .duplicates import find_duplicates
from .inspect import missing_count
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


def summary_payload(summary: Summary) -> dict[str, int]:
    return {
        "rows": summary.rows,
        "duplicates": summary.duplicates,
        "invalid": summary.invalid,
        "changed": summary.changed,
    }


def inspection_payload(
    table: Table,
    *,
    missing: bool = False,
    duplicates: bool = False,
    stats: bool = False,
    column: str | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "file": str(table.path),
        "rows": table.row_count,
        "columns": list(table.headers),
        "summary": summary_payload(summarise(table)),
    }

    if missing:
        payload["missing"] = [
            {
                "column": name,
                "count": missing_count(table, index),
            }
            for index, name in enumerate(table.headers)
        ]

    if duplicates:
        payload["duplicates"] = [
            {
                "records": list(group.records),
                "row": list(group.row),
            }
            for group in find_duplicates(table)
        ]

    if stats:
        payload["stats"] = [
            {
                "column": item.column,
                "filled": item.filled,
                "missing": item.missing,
                "distinct": item.distinct,
            }
            for item in all_column_stats(table)
        ]

    if column is not None:
        index = find_column(table, column)
        counts = value_counts(table, index)
        shown = counts[:SAMPLE_LIMIT]
        payload["values"] = {
            "column": table.headers[index].strip(),
            "distinct": len(counts),
            "shown": len(shown),
            "items": [
                {"value": value, "count": count}
                for value, count in shown
            ],
        }

    return payload
