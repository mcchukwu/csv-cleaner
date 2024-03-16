from __future__ import annotations

from .models import Table


def print_inspection(table: Table) -> None:
    print(f"File: {table.path}")
    print(f"Rows: {table.row_count}")
    print(f"Columns: {len(table.headers)}")
    print()
    print("Columns")
    for name in table.headers:
        print(f"  {name!r}")
