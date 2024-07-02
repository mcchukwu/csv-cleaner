from __future__ import annotations

import codecs

from .errors import UsageError


def check_encoding(value: str) -> str:
    try:
        codecs.lookup(value)
    except LookupError as exc:
        raise UsageError(f"unknown encoding: {value}") from exc
    return value
