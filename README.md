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

## Commands

### Inspect

```bash
python -m csvcleaner inspect sample_data/messy_contacts.csv --missing --duplicates
```

Shows the file path, row and column counts, the header names and a summary.
`--missing` counts empty and whitespace-only values per column.
`--duplicates` lists repeated records; record numbers include the header.

### Validate

```bash
python -m csvcleaner validate sample_data/messy_contacts.csv --required Email --required City
```

Checks that the named columns are present. Names are compared after trimming
surrounding spaces. A missing column exits with status 1.

### Clean

```bash
python -m csvcleaner clean sample_data/messy_contacts.csv --output cleaned.csv
```

Trims surrounding whitespace from every header and value and writes a new
file. The input file is not changed. `--output` is required and the file is
replaced if it already exists.

Every command ends with a summary of rows processed, duplicates found,
invalid rows and rows changed.

## Sample data

`sample_data/messy_contacts.csv` is a fictional contacts export with padded
headers, surrounding whitespace, missing values and one exact duplicate. It
shows what the cleaner does; it is not real contact data.

## Exit codes

- `0`: the command finished and found no data problems.
- `1`: the file could not be read as CSV or validation found a problem.
- `2`: a path or option was invalid, such as a missing file or output
  directory.

## Limits

- Input must be UTF-8 and comma-separated.
- Only surrounding whitespace is cleaned. Values, headers, duplicates and
  columns are otherwise kept as they are.
- Duplicate detection compares complete raw records. Rows that differ only
  by surrounding whitespace stay separate until `clean` trims them.
- There is no preview or dry run; `clean` writes the output file directly.
