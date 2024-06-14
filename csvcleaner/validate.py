from __future__ import annotations

import re
from dataclasses import dataclass

from .columns import find_column
from .inspect import value_at
from .models import Table

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


@dataclass(frozen=True)
class ColumnCheck:
    name: str
    present: bool


@dataclass(frozen=True)
class RowIssue:
    record: int
    column: str
    message: str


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
                    RowIssue(record=record, column=column, message="is empty")
                )
    return tuple(sorted(issues, key=lambda issue: (issue.record, issue.column)))


def print_issues(
    title: str,
    issues: tuple[RowIssue, ...],
    *,
    none_message: str,
) -> None:
    print(title)
    if not issues:
        print(f"  {none_message}")
        return
    for issue in issues:
        print(f"  record {issue.record}: {issue.column} {issue.message}")


def check_emails(
    table: Table,
    names: list[str],
) -> tuple[RowIssue, ...]:
    issues: list[RowIssue] = []
    for name in names:
        index = find_column(table, name)
        column = table.headers[index].strip()
        for record, row in enumerate(table.rows, start=2):
            value = value_at(row, index).strip()
            if value and not EMAIL_PATTERN.fullmatch(value):
                issues.append(
                    RowIssue(
                        record=record,
                        column=column,
                        message=f"{value!r} is not an email address",
                    )
                )
    return tuple(sorted(issues, key=lambda issue: (issue.record, issue.column)))
