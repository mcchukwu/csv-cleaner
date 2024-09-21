from __future__ import annotations

import argparse
import io
import json
import logging
import sys
from contextlib import redirect_stdout
from pathlib import Path

from . import __version__
from .clean import (
    apply_case,
    check_output_path,
    check_overwrite,
    count_changed_rows,
    dedupe,
    drop_incomplete,
    fill_empty,
    normalise_headers,
    limit_rows,
    rename_columns,
    select_columns,
    sort_rows,
    trim_table,
    unique_rows,
    write_table,
)
from .columns import find_column, print_column_stats, print_column_values
from .delimiters import check_delimiter
from .errors import EXIT_DATA, EXIT_OK, EXIT_USAGE, DataError, UsageError
from .filters import filter_rows
from .inspect import print_inspection
from .reader import read_table
from .report import (
    check_report_path,
    inspection_payload,
    print_summary,
    report_payload,
    summarise,
    write_report,
)
from .validate import (
    check_dates,
    check_emails,
    check_numbers,
    check_required_columns,
    check_required_fields,
    print_issues,
    print_validation,
)

logger = logging.getLogger("csvcleaner")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csvcleaner",
        description="Inspect and clean CSV files.",
        epilog=(
            "examples:\n"
            "  csvcleaner inspect sample_data/messy_contacts.csv --missing\n"
            "  csvcleaner validate sample_data/messy_contacts.csv "
            "--required Email --email Email\n"
            "  csvcleaner clean sample_data/messy_contacts.csv "
            "--output cleaned.csv\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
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
        epilog=(
            "examples:\n"
            "  csvcleaner inspect data.csv\n"
            "  csvcleaner inspect data.csv --missing --duplicates\n"
            "  csvcleaner inspect data.csv --column City --stats --json\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    inspect_parser.add_argument("path", type=Path, help="CSV file to inspect")
    inspect_parser.add_argument(
        "--report",
        type=Path,
        metavar="PATH",
        help="write the summary as JSON",
    )
    inspect_parser.add_argument(
        "--quiet",
        action="store_true",
        help="print only errors",
    )
    inspect_parser.add_argument(
        "--verbose",
        action="store_true",
        help="log each phase to stderr",
    )
    inspect_parser.add_argument(
        "--where",
        action="append",
        default=[],
        metavar="NAME=VALUE",
        help="keep rows where a column matches (repeatable)",
    )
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
    inspect_parser.add_argument(
        "--column",
        metavar="NAME",
        help="show first distinct values for a column",
    )
    inspect_parser.add_argument(
        "--stats",
        action="store_true",
        help="show filled, missing and distinct counts per column",
    )
    inspect_parser.add_argument(
        "--json",
        action="store_true",
        help="print the inspection as JSON",
    )
    inspect_parser.add_argument(
        "--delimiter",
        metavar="CHAR",
        help="input delimiter (default: detect)",
    )
    inspect_parser.add_argument(
        "--encoding",
        default="utf-8",
        metavar="NAME",
        help="text encoding (default: utf-8)",
    )

    validate_parser = subparsers.add_parser(
        "validate",
        help="check required columns",
        epilog=(
            "examples:\n"
            "  csvcleaner validate data.csv --required Email\n"
            "  csvcleaner validate data.csv "
            "--required-field Email --email Email\n"
            "  csvcleaner validate data.csv --date joined --number amount\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    validate_parser.add_argument("path", type=Path, help="CSV file to validate")
    validate_parser.add_argument(
        "--report",
        type=Path,
        metavar="PATH",
        help="write the summary as JSON",
    )
    validate_parser.add_argument(
        "--quiet",
        action="store_true",
        help="print only errors",
    )
    validate_parser.add_argument(
        "--verbose",
        action="store_true",
        help="log each phase to stderr",
    )
    validate_parser.add_argument(
        "--where",
        action="append",
        default=[],
        metavar="NAME=VALUE",
        help="keep rows where a column matches (repeatable)",
    )
    validate_parser.add_argument(
        "--required",
        action="append",
        default=[],
        metavar="COLUMN",
        help="column that must be present (repeatable)",
    )
    validate_parser.add_argument(
        "--required-field",
        action="append",
        default=[],
        metavar="NAME",
        help="column that must have a value in every row (repeatable)",
    )
    validate_parser.add_argument(
        "--email",
        action="append",
        default=[],
        metavar="NAME",
        help="column of email addresses to check (repeatable)",
    )
    validate_parser.add_argument(
        "--date",
        action="append",
        default=[],
        metavar="NAME",
        help="column of ISO dates to check (repeatable)",
    )
    validate_parser.add_argument(
        "--number",
        action="append",
        default=[],
        metavar="NAME",
        help="column of numbers to check (repeatable)",
    )
    validate_parser.add_argument(
        "--delimiter",
        metavar="CHAR",
        help="input delimiter (default: detect)",
    )
    validate_parser.add_argument(
        "--encoding",
        default="utf-8",
        metavar="NAME",
        help="text encoding (default: utf-8)",
    )

    clean_parser = subparsers.add_parser(
        "clean",
        help="trim values and write a new file",
        epilog=(
            "examples:\n"
            "  csvcleaner clean data.csv --output cleaned.csv\n"
            "  csvcleaner clean data.csv --output cleaned.csv "
            "--force --dedupe --empty-as N/A\n"
            "  csvcleaner clean data.csv --dry-run "
            "--where City=Lagos --sort City --limit 10\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    clean_parser.add_argument("path", type=Path, help="CSV file to clean")
    clean_parser.add_argument(
        "--report",
        type=Path,
        metavar="PATH",
        help="write the summary as JSON",
    )
    clean_parser.add_argument(
        "--quiet",
        action="store_true",
        help="print only errors",
    )
    clean_parser.add_argument(
        "--verbose",
        action="store_true",
        help="log each phase to stderr",
    )
    clean_parser.add_argument(
        "--where",
        action="append",
        default=[],
        metavar="NAME=VALUE",
        help="keep rows where a column matches (repeatable)",
    )
    clean_parser.add_argument(
        "--sort",
        metavar="NAME",
        help="sort rows by a column",
    )
    clean_parser.add_argument(
        "--limit",
        type=int,
        metavar="N",
        help="keep the first N rows after filtering and sorting",
    )
    clean_parser.add_argument(
        "--output",
        type=Path,
        metavar="PATH",
        help="cleaned CSV file to write",
    )
    clean_parser.add_argument(
        "--drop-incomplete",
        action="store_true",
        help="drop rows with a blank required field",
    )
    clean_parser.add_argument(
        "--required-field",
        action="append",
        default=[],
        metavar="NAME",
        help="required column for --drop-incomplete (repeatable)",
    )
    clean_parser.add_argument(
        "--dedupe",
        action="store_true",
        help="remove repeated rows after trimming",
    )
    clean_parser.add_argument(
        "--empty-as",
        metavar="VALUE",
        help="write this value in place of blank cells",
    )
    clean_parser.add_argument(
        "--unique",
        metavar="NAME",
        help="keep the first row for each value in a column",
    )
    clean_parser.add_argument(
        "--lower",
        action="append",
        default=[],
        metavar="NAME",
        help="lowercase a column (repeatable)",
    )
    clean_parser.add_argument(
        "--upper",
        action="append",
        default=[],
        metavar="NAME",
        help="uppercase a column (repeatable)",
    )
    clean_parser.add_argument(
        "--title",
        action="append",
        default=[],
        metavar="NAME",
        help="title-case a column (repeatable)",
    )
    clean_parser.add_argument(
        "--normalise-headers",
        action="store_true",
        help="trim headers and convert them to snake_case",
    )
    clean_parser.add_argument(
        "--columns",
        metavar="NAME,NAME",
        help="keep and order these columns in the output",
    )
    clean_parser.add_argument(
        "--rename",
        action="append",
        default=[],
        metavar="OLD=NEW",
        help="rename a column in the output (repeatable)",
    )
    clean_parser.add_argument(
        "--delimiter",
        metavar="CHAR",
        help="input delimiter (default: detect)",
    )
    clean_parser.add_argument(
        "--encoding",
        default="utf-8",
        metavar="NAME",
        help="text encoding for reading and writing (default: utf-8)",
    )
    clean_parser.add_argument(
        "--out-delimiter",
        default=",",
        metavar="CHAR",
        help="output delimiter (default: comma)",
    )
    clean_parser.add_argument(
        "--newline",
        type=str.lower,
        choices=("lf", "crlf"),
        default="crlf",
        help="output line ending (default: crlf)",
    )
    clean_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report what would change without writing a file",
    )
    clean_parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing output file",
    )
    return parser


def run(args: argparse.Namespace) -> int:
    if args.command == "inspect":
        logger.info("inspecting %s", args.path)
        if args.report is not None:
            check_report_path(args.path, args.report)
        table = read_table(
            args.path,
            delimiter=args.delimiter,
            encoding=args.encoding,
        )
        table = filter_rows(table, args.where)
        logger.info("kept %d rows", table.row_count)
        if args.json:
            payload = inspection_payload(
                table,
                missing=args.missing,
                duplicates=args.duplicates,
                stats=args.stats,
                column=args.column,
            )
            print(json.dumps(payload, indent=2))
            if args.report is not None:
                write_report(
                    args.report,
                    report_payload("inspect", table, summarise(table)),
                )
            return EXIT_OK
        print_inspection(
            table,
            show_missing=args.missing,
            show_duplicates=args.duplicates,
        )
        if args.stats:
            print()
            print_column_stats(table)
        if args.column is not None:
            index = find_column(table, args.column)
            print()
            print_column_values(table, index)
        print()
        summary = summarise(table)
        print_summary(summary)
        if args.report is not None:
            write_report(
                args.report,
                report_payload("inspect", table, summary),
            )
        return EXIT_OK
    if args.command == "validate":
        logger.info("validating %s", args.path)
        if args.report is not None:
            check_report_path(args.path, args.report)
        table = read_table(
            args.path,
            delimiter=args.delimiter,
            encoding=args.encoding,
        )
        table = filter_rows(table, args.where)
        logger.info("kept %d rows", table.row_count)
        checks = check_required_columns(table, args.required)
        ok = print_validation(checks)

        invalid_records: set[int] = set()
        if args.required_field:
            field_issues = check_required_fields(table, args.required_field)
            invalid_records.update(issue.record for issue in field_issues)
            print()
            print_issues(
                "Required fields",
                field_issues,
                none_message="no blank values",
                path=table.path,
            )

        if args.email:
            email_issues = check_emails(table, args.email)
            invalid_records.update(issue.record for issue in email_issues)
            print()
            print_issues(
                "Emails",
                email_issues,
                none_message="no invalid addresses",
                path=table.path,
            )

        if args.date:
            date_issues = check_dates(table, args.date)
            invalid_records.update(issue.record for issue in date_issues)
            print()
            print_issues(
                "Dates",
                date_issues,
                none_message="no invalid dates",
                path=table.path,
            )

        if args.number:
            number_issues = check_numbers(table, args.number)
            invalid_records.update(issue.record for issue in number_issues)
            print()
            print_issues(
                "Numbers",
                number_issues,
                none_message="no invalid numbers",
                path=table.path,
            )

        print()
        invalid = 0 if ok else table.row_count
        if ok:
            invalid = len(invalid_records)
        summary = summarise(table, invalid=invalid)
        print_summary(summary)
        if args.report is not None:
            write_report(
                args.report,
                report_payload("validate", table, summary),
            )
        return EXIT_OK if ok and not invalid_records else EXIT_DATA
    if args.command == "clean":
        logger.info("cleaning %s", args.path)
        if args.report is not None:
            check_report_path(args.path, args.report)
        if args.output is None and not args.dry_run:
            raise UsageError(
                "--output is required unless --dry-run is used"
            )
        check_delimiter(args.out_delimiter)
        if not args.dry_run:
            check_output_path(args.path, args.output)
            check_overwrite(args.output, force=args.force)
        table = read_table(
            args.path,
            delimiter=args.delimiter,
            encoding=args.encoding,
        )
        table = filter_rows(table, args.where)
        logger.info("kept %d rows", table.row_count)
        prepared = trim_table(table)
        logger.info("trimmed values")
        prepared = apply_case(
            prepared,
            lower=args.lower,
            upper=args.upper,
            title=args.title,
        )
        if args.lower or args.upper or args.title:
            logger.info("applied case changes")
        comparison = prepared
        if args.empty_as is not None:
            comparison = fill_empty(comparison, args.empty_as)
        changed = count_changed_rows(table, comparison)
        current = prepared
        dropped = 0

        if args.drop_incomplete:
            if not args.required_field:
                raise UsageError(
                    "--drop-incomplete needs at least one --required-field"
                )
            current, dropped = drop_incomplete(current, args.required_field)
            logger.info("dropped %d incomplete rows", dropped)
            label = "row" if dropped == 1 else "rows"
            print(f"Dropped {dropped} incomplete {label}")
        elif args.required_field:
            raise UsageError(
                "--required-field only applies with --drop-incomplete"
            )

        if args.dedupe:
            current, removed = dedupe(current)
            logger.info("removed %d duplicate rows", removed)
            label = "row" if removed == 1 else "rows"
            print(f"Removed {removed} duplicate {label}")

        if args.unique is not None:
            current, removed_keys = unique_rows(current, args.unique)
            logger.info("removed %d duplicate keys", removed_keys)
            label = "key" if removed_keys == 1 else "keys"
            print(f"Removed {removed_keys} duplicate {label}")

        if args.empty_as is not None:
            current = fill_empty(current, args.empty_as)
            logger.info("filled empty values")

        if args.sort is not None:
            current = sort_rows(current, args.sort)
            logger.info("sorted rows by %s", args.sort)

        if args.limit is not None:
            current = limit_rows(current, args.limit)
            logger.info("limited to %d rows", current.row_count)

        if args.columns is not None:
            current = select_columns(current, args.columns)
            logger.info("selected columns")

        if args.rename:
            current = rename_columns(current, args.rename)
            logger.info("renamed columns")

        if args.normalise_headers:
            current = normalise_headers(current)
            logger.info("normalised headers")

        if args.dry_run:
            logger.info("dry run: no file written")
            print("Dry run: no file written")
            if args.output is not None:
                print(f"Would write {current.row_count} rows to {args.output}")
            else:
                print(f"Would write {current.row_count} rows")
        else:
            logger.info("writing %s", args.output)
            write_table(
                current,
                args.output,
                delimiter=args.out_delimiter,
                encoding=args.encoding,
                line_ending="\n" if args.newline == "lf" else "\r\n",
            )
            logger.info("wrote %d rows", current.row_count)
            print(f"Wrote {current.row_count} rows to {args.output}")

        print()
        summary = summarise(
            prepared,
            invalid=dropped,
            changed=changed,
        )
        print_summary(summary)
        if args.report is not None:
            write_report(
                args.report,
                report_payload(
                    "clean",
                    table,
                    summary,
                    output=args.output,
                    dry_run=args.dry_run,
                ),
            )
        return EXIT_OK
    raise UsageError(f"unknown command: {args.command}")


def configure_logging(verbose: bool, quiet: bool) -> None:
    logger.handlers.clear()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    if quiet:
        logger.setLevel(logging.ERROR)
    elif verbose:
        logger.setLevel(logging.INFO)
    else:
        logger.setLevel(logging.WARNING)
    logger.propagate = False


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(
        getattr(args, "verbose", False),
        getattr(args, "quiet", False),
    )
    try:
        if getattr(args, "quiet", False):
            with redirect_stdout(io.StringIO()):
                return run(args)
        return run(args)
    except DataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_DATA
    except UsageError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE
