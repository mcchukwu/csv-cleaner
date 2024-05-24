from __future__ import annotations

import argparse
from pathlib import Path

from . import __version__
from .inspect import print_inspection
from .reader import read_table
from .validate import check_required_columns, print_validation


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csvcleaner",
        description="Inspect and clean CSV files.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser(
        "inspect",
        help="show columns and row count",
    )
    inspect_parser.add_argument("path", type=Path, help="CSV file to inspect")
    inspect_parser.add_argument(
        "--missing",
        action="store_true",
        help="show missing value counts",
    )
    inspect_parser.add_argument(
        "--duplicates",
        action="store_true",
        help="show repeated records",
    )

    validate_parser = subparsers.add_parser(
        "validate",
        help="check required columns",
    )
    validate_parser.add_argument("path", type=Path, help="CSV file to validate")
    validate_parser.add_argument(
        "--required",
        action="append",
        default=[],
        metavar="COLUMN",
        help="column that must be present (repeatable)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "inspect":
        table = read_table(args.path)
        print_inspection(
            table,
            show_missing=args.missing,
            show_duplicates=args.duplicates,
        )
        return 0
    if args.command == "validate":
        table = read_table(args.path)
        checks = check_required_columns(table, args.required)
        return 0 if print_validation(checks) else 1
    parser.error(f"unknown command: {args.command}")
    return 2
