from __future__ import annotations

from .duplicates import print_duplicates
from .models import Table


def value_at(row: tuple[str, ...], index: int) -> str:
    return row[index] if index < len(row) else ""


def missing_count(table: Table, index: int) -> int:
    return sum(1 for row in table.rows if not value_at(row, index).strip())


def print_inspection(
    table: Table,
    *,
    show_missing: bool = False,
    show_duplicates: bool = False,
) -> None:
    print(f"File: {table.path}")
    print(f"Rows: {table.row_count}")
    print(f"Columns: {len(table.headers)}")
    print()
    print("Columns")
    for name in table.headers:
        print(f"  {name!r}")

    if show_missing:
        print()
        print("Missing values")
        for index, name in enumerate(table.headers):
            print(f"  {name!r}: {missing_count(table, index)}")

    if show_duplicates:
        print()
        print_duplicates(table)
