from __future__ import annotations

import csv
import io
from pathlib import Path

from .charsets import check_encoding
from .delimiters import check_delimiter, sniff_delimiter
from .errors import DataError, UsageError
from .models import Table


class EmptyFileError(DataError):
    """Raised when a CSV file has no header row."""


def read_table(
    path: Path,
    *,
    delimiter: str | None = None,
    encoding: str = "utf-8",
) -> Table:
    if delimiter is not None:
        delimiter = check_delimiter(delimiter)
    encoding = check_encoding(encoding)
    try:
        handle = path.open("r", encoding=encoding, newline="")
    except FileNotFoundError as exc:
        raise UsageError(f"file not found: {path}") from exc
    except IsADirectoryError as exc:
        raise UsageError(f"not a file: {path}") from exc
    except OSError as exc:
        raise UsageError(f"cannot read {path}: {exc.strerror or exc}") from exc

    with handle:
        try:
            text = handle.read().removeprefix("\ufeff")
            if delimiter is None:
                delimiter = sniff_delimiter(text)
            reader = csv.reader(
                io.StringIO(text, newline=""),
                delimiter=delimiter,
                strict=True,
            )
            headers = next(reader)
            rows = [tuple(row) for row in reader if row]
        except StopIteration as exc:
            raise EmptyFileError(f"file is empty: {path}") from exc
        except UnicodeDecodeError as exc:
            raise DataError(f"could not decode {path}: {exc.reason}") from exc
        except csv.Error as exc:
            raise DataError(f"could not parse {path}: {exc}") from exc

    return Table(path=path, headers=tuple(headers), rows=tuple(rows))
