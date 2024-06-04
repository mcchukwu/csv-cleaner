from __future__ import annotations


class CsvCleanerError(Exception):
    """An expected error that the CLI reports without a traceback."""


class DataError(CsvCleanerError):
    """The input data cannot be used."""


class UsageError(CsvCleanerError):
    """A file path or option cannot be used."""
