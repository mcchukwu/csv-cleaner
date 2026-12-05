# CSV Cleaner

A small command-line tool for inspecting, validating and cleaning CSV files.
It uses only the Python standard library.

## Requirements

- Python 3.11

No third-party packages are needed.

## Running

Run the commands from the repository root.

```bash
python -m csvcleaner --help
```

Typical commands:

```bash
python -m csvcleaner inspect sample_data/messy_contacts.csv --missing --duplicates
python -m csvcleaner validate sample_data/messy_contacts.csv --required Email --email Email
python -m csvcleaner clean sample_data/messy_contacts.csv --output cleaned.csv
```

## Inspect

```bash
python -m csvcleaner inspect FILE [options]
```

Shows the file path, row and column counts, header names and a summary.

- `--missing` counts empty and whitespace-only values per column.
- `--duplicates` lists repeated records. Record numbers include the header as
  record 1, so the first data row is record 2.
- `--column NAME` shows the first five distinct values in a column and their
  counts. Values are shown as written, so surrounding spaces are visible.
- `--stats` shows filled, missing and distinct counts per column. Distinct
  counts use trimmed, non-empty values.
- `--json` prints the inspection as JSON instead of text.

## Validate

```bash
python -m csvcleaner validate FILE [options]
```

Checks required columns and field values. Each issue names the file, record,
column and 1-based column number.

- `--required COLUMN` requires a column to exist. Repeat it for more columns.
- `--required-field NAME` reports rows where a column is blank.
- `--email NAME` checks a simple `local@domain.tld` address shape.
- `--date NAME` accepts ISO dates in `YYYY-MM-DD` form that exist on the
  calendar.
- `--number NAME` accepts plain decimal values such as `10`, `-3.25`, `+4`,
  `.5` and `5.`; exponents, thousands separators, `NaN` and `Infinity` are
  rejected.

All rule options are repeatable. Format rules skip blank values; use
`--required-field` to report blanks. A missing rule column is a usage error,
and any issue exits with status 1.

## Clean

```bash
python -m csvcleaner clean FILE --output OUT [options]
```

Trims surrounding whitespace from headers and values and writes a new file.
The input file is not changed.

The order is: trim values, apply case changes, drop incomplete rows, remove
full-row duplicates, apply unique keys, fill blanks, sort, limit, select
columns, rename columns, normalise headers, escape formulas, then write.

- `--drop-incomplete` drops rows with a blank `--required-field`. Both options
  must be used together.
- `--dedupe` removes repeated rows after trimming and case changes, keeping the
  first.
- `--unique NAME` keeps the first row for each trimmed non-blank value in a
  column. Blank keys are kept.
- `--empty-as VALUE` writes a placeholder in blank cells after the duplicate
  rules run.
- `--lower NAME`, `--upper NAME` and `--title NAME` change case in named
  columns. They are repeatable and apply in that order.
- `--sort NAME` sorts rows stably by a trimmed column value.
- `--limit N` keeps the first N rows after filtering and sorting.
- `--columns NAME,NAME` keeps and orders the chosen output columns.
- `--rename OLD=NEW` renames a column in the output only. Repeat it for more
  columns.
- `--normalise-headers` trims headers and converts them to snake_case. Blank
  headers become `column_1`, `column_2` and so on.
- `--escape-formulas` prefixes data cells that start with `=`, `+`, `-` or `@`
  with an apostrophe, so spreadsheet software treats them as text. Headers are
  left alone and an already escaped cell is not prefixed again.
- `--newline lf|crlf` chooses the output line ending; the default is CRLF.
- `--delimiter CHAR` sets the input delimiter. When it is omitted, comma,
  semicolon, tab and pipe are detected.
- `--out-delimiter CHAR` sets the output delimiter; the default is a comma.
- `--encoding NAME` sets the text encoding for reading and writing; the
  default is UTF-8.
- `--dry-run` reports what would change and writes nothing. `--output` is
  optional in this mode.

Output safety:

- An existing output file is only replaced when `--force` is given.
- Output is written to a temporary file in the destination directory and moved
  into place only after the write succeeds.
- A directory, the input file itself, a missing parent directory and an
  unwritable parent are rejected before writing.
- New output files use a normal umask-based mode; a replaced file keeps its
  existing mode.

## Filtering and sorting

`--where NAME=VALUE` is available on inspect, validate and clean. It keeps rows
whose trimmed value in that column matches the trimmed value. Repeat it to
require several matches (AND). Filtering happens before validation or
cleaning.

`clean --sort NAME` sorts after filtering, and `clean --limit N` keeps the
first N rows after sorting. Sorting is stable, so equal keys keep their input
order.

## Reports and output modes

- `--report PATH` writes the summary as a flat JSON object with `command`,
  `file`, `rows`, `duplicates`, `invalid` and `changed`. Clean also records
  `output` and `dry_run`.
- `--quiet` prints only errors. Reports are still written and the exit code
  carries the result.
- `--verbose` logs each phase to standard error. `--quiet` wins if both are
  given.

Every command ends with an aligned summary of rows processed, duplicates
found, invalid rows and rows changed.

## Exit codes

- `0`: the command finished and found no data problems.
- `1`: the file could not be read as CSV or validation found a problem.
- `2`: a path or option was invalid, such as a missing file, an unknown column
  or an existing output without `--force`.

## Sample data

`sample_data/messy_contacts.csv` is a fictional contacts export with padded
headers, surrounding whitespace, missing values and one exact duplicate. It is
not real contact data.

`sample_data/semicolon_bom.csv` is a smaller fictional export that uses
semicolons and starts with a UTF-8 BOM.

## Limits

- Input defaults to UTF-8. Use `--encoding` for another codec.
- Comma, semicolon, tab and pipe delimiters are detected when `--delimiter` is
  omitted. A single-column file falls back to a comma.
- Quoted fields may contain the delimiter, line breaks and quoted newline
  characters; each quoted record stays in one row.
- The whole input file is read into memory before it is parsed. This tool is
  for small and medium CSV files, not streaming workloads.
- Cleaning only trims surrounding whitespace and applies the requested rules.
  It does not change values otherwise.
- Rows shorter than the header are padded with empty fields so trailing empty
  fields are kept in the output.
- Duplicate detection compares complete raw records. `--unique` compares
  trimmed values and ignores blank keys.
- Reports are written directly and can replace an existing report file.
- Spreadsheet formula protection is opt-in: use `--escape-formulas` when the
  output will be opened in a spreadsheet. It also prefixes negative numbers,
  because `-` is one of the characters a spreadsheet may evaluate.
