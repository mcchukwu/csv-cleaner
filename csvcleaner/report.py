from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from .columns import (
    SAMPLE_LIMIT,
    all_column_stats,
    find_column,
    value_counts,
)
from .duplicates import find_duplicates
from .errors import UsageError
from .inspect import missing_count
from .models import Table

logger = logging.getLogger("csvcleaner")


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
    entries = (
        ("rows processed", summary.rows),
        ("duplicates found", summary.duplicates),
        ("invalid rows", summary.invalid),
        ("rows changed", summary.changed),
    )
    for label, value in entries:
        print(f"  {label + ':':<18}{value}")


def summary_payload(summary: Summary) -> dict[str, int]:
    return {
        "rows": summary.rows,
        "duplicates": summary.duplicates,
        "invalid": summary.invalid,
        "changed": summary.changed,
    }


def report_payload(
    command: str,
    table: Table,
    summary: Summary,
    *,
    output: Path | None = None,
    dry_run: bool = False,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "command": command,
        "file": str(table.path),
        "rows": summary.rows,
        "duplicates": summary.duplicates,
        "invalid": summary.invalid,
        "changed": summary.changed,
    }
    if command == "clean":
        payload["dry_run"] = dry_run
        if output is not None:
            payload["output"] = str(output)
    return payload


def check_report_path(input_path: Path, report_path: Path) -> None:
    if report_path.resolve() == input_path.resolve():
        raise UsageError("report cannot be the input file")
    if report_path.exists() and report_path.is_dir():
        raise UsageError(f"not a file: {report_path}")


def write_report(path: Path, payload: dict[str, object]) -> None:
    try:
        path.write_text(
            json.dumps(payload, indent=2) + "\n",
            encoding="utf-8",
        )
        logger.info("wrote report to %s", path)
    except IsADirectoryError as exc:
        raise UsageError(f"not a file: {path}") from exc
    except FileNotFoundError as exc:
        raise UsageError(
            f"report directory does not exist: {path.parent}"
        ) from exc
    except OSError as exc:
        raise UsageError(
            f"cannot write report {path}: {exc.strerror or exc}"
        ) from exc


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
