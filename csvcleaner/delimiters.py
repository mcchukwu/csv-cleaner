from __future__ import annotations

import csv

from .errors import UsageError

SNIFF_DELIMITERS = ",;\t|"


def check_delimiter(value: str) -> str:
    if len(value) != 1 or value in "\r\n":
        raise UsageError("delimiter must be one character")
    return value


def sniff_delimiter(sample: str) -> str:
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=SNIFF_DELIMITERS)
    except csv.Error:
        return ","
    return dialect.delimiter
