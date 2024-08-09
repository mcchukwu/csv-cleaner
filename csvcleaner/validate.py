from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .columns import find_column
from .inspect import value_at
from .models import Table

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
NUMBER_PATTERN = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)")


@dataclass(frozen=True)
class ColumnCheck:
    name: str
    present: bool


@dataclass(frozen=True)
class RowIssue:
    record: int
    column: str
    message: str
    column_index: int


def check_required_columns(
    table: Table,
    required: list[str],
) -> tuple[ColumnCheck, ...]:
    present = {header.strip() for header in table.headers}
    return tuple(
        ColumnCheck(name=name, present=name.strip() in present)
        for name in required
    )


def print_validation(checks: tuple[ColumnCheck, ...]) -> bool:
    print("Required columns")
    if not checks:
        print("  no required columns given")
        return True

    missing = 0
    for check in checks:
        state = "present" if check.present else "missing"
        print(f"  {check.name}: {state}")
        if not check.present:
            missing += 1

    print()
    if missing:
        label = "column" if missing == 1 else "columns"
        print(f"{missing} required {label} missing")
        return False
    print("All required columns present")
    return True


def check_required_fields(
    table: Table,
    names: list[str],
) -> tuple[RowIssue, ...]:
    issues: list[RowIssue] = []
    for name in names:
        index = find_column(table, name)
        column = table.headers[index].strip()
        for record, row in enumerate(table.rows, start=2):
            if not value_at(row, index).strip():
                issues.append(
                    RowIssue(
                        record=record,
                        column=column,
                        message="is empty",
                        column_index=index + 1,
                    )
                )
    return tuple(sorted(issues, key=lambda issue: (issue.record, issue.column)))


def print_issues(
    title: str,
    issues: tuple[RowIssue, ...],
    *,
    none_message: str,
    path: Path,
) -> None:
    print(title)
    if not issues:
        print(f"  {none_message}")
        return
    for issue in issues:
        print(
            f"  {path}: record {issue.record}: "
            f"{issue.column} {issue.message} "
            f"(column {issue.column_index})"
        )


def check_emails(
    table: Table,
    names: list[str],
) -> tuple[RowIssue, ...]:
    return _check_column(
        table,
        names,
        is_valid=lambda value: EMAIL_PATTERN.fullmatch(value) is not None,
        message="is not an email address",
    )


def _check_column(
    table: Table,
    names: list[str],
    *,
    is_valid: Callable[[str], bool],
    message: str,
) -> tuple[RowIssue, ...]:
    issues: list[RowIssue] = []
    for name in names:
        index = find_column(table, name)
        column = table.headers[index].strip()
        for record, row in enumerate(table.rows, start=2):
            value = value_at(row, index).strip()
            if value and not is_valid(value):
                issues.append(
                    RowIssue(
                        record=record,
                        column=column,
                        message=f"{value!r} {message}",
                        column_index=index + 1,
                    )
                )
    return tuple(sorted(issues, key=lambda issue: (issue.record, issue.column)))


def _is_iso_date(value: str) -> bool:
    if not DATE_PATTERN.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def check_dates(
    table: Table,
    names: list[str],
) -> tuple[RowIssue, ...]:
    return _check_column(
        table,
        names,
        is_valid=_is_iso_date,
        message="is not an ISO date",
    )


def check_numbers(
    table: Table,
    names: list[str],
) -> tuple[RowIssue, ...]:
    return _check_column(
        table,
        names,
        is_valid=lambda value: NUMBER_PATTERN.fullmatch(value) is not None,
        message="is not a number",
    )
