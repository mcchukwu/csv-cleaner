from __future__ import annotations

from .errors import UsageError


def check_delimiter(value: str) -> str:
    if len(value) != 1 or value in "\r\n":
        raise UsageError("delimiter must be one character")
    return value
