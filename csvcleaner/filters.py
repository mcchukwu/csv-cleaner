from __future__ import annotations

from .columns import find_column
from .errors import UsageError
from .inspect import value_at
from .models import Table


def parse_where(spec: str) -> tuple[str, str]:
    name, separator, value = spec.partition("=")
    if not separator or not name.strip():
        raise UsageError(f"--where needs NAME=VALUE: {spec}")
    return name.strip(), value.strip()


def filter_rows(table: Table, conditions: list[str]) -> Table:
    rows = table.rows
    for spec in conditions:
        name, wanted = parse_where(spec)
        index = find_column(table, name)
        rows = tuple(
            row
            for row in rows
            if value_at(row, index).strip() == wanted
        )
    return Table(path=table.path, headers=table.headers, rows=rows)
