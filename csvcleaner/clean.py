from __future__ import annotations

import csv
import os
import re
import tempfile
from collections.abc import Callable
from pathlib import Path

from .charsets import check_encoding
from .columns import find_column
from .delimiters import check_delimiter
from .errors import UsageError
from .inspect import value_at
from .models import Table

FORMULA_PREFIXES = ("=", "+", "-", "@")


def trim_table(table: Table) -> Table:
    headers = tuple(header.strip() for header in table.headers)
    width = len(headers)

    def trim_row(row: tuple[str, ...]) -> tuple[str, ...]:
        values = tuple(value.strip() for value in row)
        if len(values) < width:
            return values + ("",) * (width - len(values))
        return values

    rows = tuple(trim_row(row) for row in table.rows)
    return Table(path=table.path, headers=headers, rows=rows)


def fill_empty(table: Table, placeholder: str) -> Table:
    rows = tuple(
        tuple(
            placeholder if not cell.strip() else cell
            for cell in row
        )
        for row in table.rows
    )
    return Table(path=table.path, headers=table.headers, rows=rows)


def escape_formulas(table: Table) -> Table:
    # A leading apostrophe keeps spreadsheet software from evaluating the cell.
    rows = tuple(
        tuple(
            f"'{cell}" if cell.startswith(FORMULA_PREFIXES) else cell
            for cell in row
        )
        for row in table.rows
    )
    return Table(path=table.path, headers=table.headers, rows=rows)


def write_table(
    table: Table,
    path: Path,
    *,
    delimiter: str = ",",
    encoding: str = "utf-8",
    line_ending: str = "\r\n",
) -> None:
    delimiter = check_delimiter(delimiter)
    encoding = check_encoding(encoding)
    if line_ending not in ("\n", "\r\n"):
        raise UsageError("line ending must be LF or CRLF")
    try:
        fd, name = tempfile.mkstemp(
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
        )
    except FileNotFoundError as exc:
        raise UsageError(
            f"output directory does not exist: {path.parent}"
        ) from exc
    except IsADirectoryError as exc:
        raise UsageError(f"not a file: {path}") from exc
    except OSError as exc:
        raise UsageError(f"cannot write {path}: {exc.strerror or exc}") from exc

    temp_path = Path(name)
    try:
        if path.exists() and not path.is_dir():
            mode = path.stat().st_mode & 0o777
        else:
            current_umask = os.umask(0)
            os.umask(current_umask)
            mode = 0o666 & ~current_umask
        os.chmod(temp_path, mode)
        with os.fdopen(fd, "w", encoding=encoding, newline="") as handle:
            writer = csv.writer(
                handle,
                delimiter=delimiter,
                lineterminator=line_ending,
            )
            writer.writerow(table.headers)
            writer.writerows(table.rows)
        os.replace(temp_path, path)
    except IsADirectoryError as exc:
        raise UsageError(f"not a file: {path}") from exc
    except OSError as exc:
        raise UsageError(f"cannot write {path}: {exc.strerror or exc}") from exc
    finally:
        temp_path.unlink(missing_ok=True)


def count_changed_rows(original: Table, cleaned: Table) -> int:
    return sum(
        1
        for before, after in zip(original.rows, cleaned.rows)
        if before != after
    )


def check_overwrite(path: Path, *, force: bool) -> None:
    if path.is_file() and not force:
        raise UsageError(
            f"output already exists: {path} (use --force to replace)"
        )


def check_output_path(input_path: Path, output_path: Path) -> None:
    if output_path.exists() and output_path.is_dir():
        raise UsageError(f"not a file: {output_path}")

    try:
        same_file = (
            output_path.exists()
            and os.path.samefile(input_path, output_path)
        )
    except OSError:
        same_file = False
    if same_file or input_path.resolve() == output_path.resolve():
        raise UsageError("output cannot be the input file")

    parent = output_path.parent
    if not parent.is_dir():
        raise UsageError(f"output directory does not exist: {parent}")
    if not os.access(parent, os.W_OK):
        raise UsageError(
            f"cannot write {output_path}: "
            f"directory is not writable: {parent}"
        )


def drop_incomplete(
    table: Table,
    required: list[str],
) -> tuple[Table, int]:
    indices = [find_column(table, name) for name in required]
    rows = tuple(
        row
        for row in table.rows
        if all(value_at(row, index).strip() for index in indices)
    )
    dropped = table.row_count - len(rows)
    return Table(path=table.path, headers=table.headers, rows=rows), dropped


def dedupe(table: Table) -> tuple[Table, int]:
    seen: set[tuple[str, ...]] = set()
    rows: list[tuple[str, ...]] = []
    for row in table.rows:
        if row in seen:
            continue
        seen.add(row)
        rows.append(row)
    removed = table.row_count - len(rows)
    return Table(path=table.path, headers=table.headers, rows=tuple(rows)), removed


def unique_rows(table: Table, name: str) -> tuple[Table, int]:
    index = find_column(table, name)
    seen: set[str] = set()
    rows: list[tuple[str, ...]] = []
    for row in table.rows:
        key = value_at(row, index).strip()
        if not key:
            rows.append(row)
            continue
        if key in seen:
            continue
        seen.add(key)
        rows.append(row)
    removed = table.row_count - len(rows)
    return Table(path=table.path, headers=table.headers, rows=tuple(rows)), removed


def sort_rows(table: Table, name: str) -> Table:
    index = find_column(table, name)
    rows = tuple(
        sorted(
            table.rows,
            key=lambda row: value_at(row, index).strip(),
        )
    )
    return Table(path=table.path, headers=table.headers, rows=rows)


def limit_rows(table: Table, count: int) -> Table:
    if count < 0:
        raise UsageError("--limit cannot be negative")
    return Table(
        path=table.path,
        headers=table.headers,
        rows=table.rows[:count],
    )


def transform_column(
    table: Table,
    index: int,
    transform: Callable[[str], str],
) -> Table:
    rows = tuple(
        tuple(
            transform(value) if position == index else value
            for position, value in enumerate(row)
        )
        for row in table.rows
    )
    return Table(path=table.path, headers=table.headers, rows=rows)


def apply_case(
    table: Table,
    *,
    lower: list[str] | None = None,
    upper: list[str] | None = None,
    title: list[str] | None = None,
) -> Table:
    steps = (
        (lower or [], str.lower),
        (upper or [], str.upper),
        (title or [], str.title),
    )
    for names, transform in steps:
        for name in names:
            index = find_column(table, name)
            table = transform_column(table, index, transform)
    return table


def normalise_headers(table: Table) -> Table:
    headers = tuple(
        snake_case(header) or f"column_{index + 1}"
        for index, header in enumerate(table.headers)
    )
    return Table(path=table.path, headers=headers, rows=table.rows)


def snake_case(value: str) -> str:
    cleaned = re.sub(r"[^0-9a-zA-Z]+", "_", value.strip())
    return cleaned.strip("_").lower()


def parse_columns(spec: str) -> list[str]:
    names = [part.strip() for part in spec.split(",")]
    if not spec.strip() or any(not name for name in names):
        raise UsageError("--columns needs a comma-separated list of columns")
    return names


def select_columns(table: Table, spec: str) -> Table:
    names = parse_columns(spec)
    indices = [find_column(table, name) for name in names]
    headers = tuple(table.headers[index] for index in indices)
    rows = tuple(
        tuple(value_at(row, index) for index in indices)
        for row in table.rows
    )
    return Table(path=table.path, headers=headers, rows=rows)


def parse_rename(spec: str) -> tuple[str, str]:
    if "=" not in spec:
        raise UsageError(f"--rename needs OLD=NEW: {spec}")
    old, new = spec.split("=", 1)
    old = old.strip()
    new = new.strip()
    if not old or not new:
        raise UsageError(f"--rename needs OLD=NEW: {spec}")
    return old, new


def rename_columns(table: Table, assignments: list[str]) -> Table:
    headers = list(table.headers)
    for spec in assignments:
        old, new = parse_rename(spec)
        headers[find_column(table, old)] = new
    return Table(path=table.path, headers=tuple(headers), rows=table.rows)
