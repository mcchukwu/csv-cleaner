from __future__ import annotations

from dataclasses import dataclass

from .models import Table


@dataclass(frozen=True)
class ColumnCheck:
    name: str
    present: bool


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
