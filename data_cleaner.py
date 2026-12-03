import argparse
import csv
import json
import re
import sys
from pathlib import Path


VERSION = "1.2.0"


def normalize_header(name):
    name = (name or "").strip().lower()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return name.strip("_")


def valid_email(value):
    """Basic email-format validation, not mailbox verification."""
    pattern = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
        r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
    )
    if not value or len(value) > 254:
        return False
    return re.fullmatch(pattern, value) is not None


def validate_paths(source, output, report):
    source = source.expanduser().resolve()
    output = output.expanduser().resolve()
    report = report.expanduser().resolve()

    if not source.exists():
        raise FileNotFoundError(f"Input file not found: {source}")

    if not source.is_file():
        raise ValueError("Input path is not a file")

    if source in (output, report):
        raise ValueError("Output and report must not overwrite the input")

    if output == report:
        raise ValueError("Output CSV and JSON report must be different files")

    return source, output, report


def clean_csv(source, output, report, required_fields=None):
    source = Path(source)
    output = Path(output)
    report = Path(report)

    source, output, report = validate_paths(
        source, output, report
    )

    with source.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file, strict=True)

        if not reader.fieldnames:
            raise ValueError("CSV has no header row")

        original_headers = reader.fieldnames
        headers = [normalize_header(h) for h in original_headers]

        if any(not h for h in headers):
            raise ValueError("Empty column name found")

        if len(set(headers)) != len(headers):
            raise ValueError("Duplicate column names found")

        if required_fields is None:
            required_fields = (
                ["email_address"]
                if "email_address" in headers else []
            )

        required_fields = list(dict.fromkeys(
            field.strip().lower()
            for field in required_fields
            if field.strip()
        ))

        missing_columns = [
            field for field in required_fields
            if field not in headers
        ]

        if missing_columns:
            raise ValueError(
                "Required columns not found: "
                + ", ".join(missing_columns)
            )

        rows = []

        for row_number, item in enumerate(reader, start=2):
            if None in item:
                raise ValueError(
                    f"Too many values in CSV row {row_number}"
                )

            row = {
                new: (item.get(old) or "").strip()
                for old, new in zip(original_headers, headers)
            }
            rows.append(row)

    unique_rows = []
    seen = set()

    for row in rows:
        key = tuple(row[h] for h in headers)
        if key not in seen:
            seen.add(key)
            unique_rows.append(row)

    blank_counts = {
        h: sum(not row[h] for row in unique_rows)
        for h in headers
    }

    required_missing = {
        h: sum(not row[h] for row in unique_rows)
        for h in required_fields
    }

    invalid_email_rows = []

    if "email_address" in headers:
        for number, row in enumerate(unique_rows, start=2):
            email = row["email_address"]
            if email and not valid_email(email):
                invalid_email_rows.append(number)

    total_cells = len(unique_rows) * len(headers)
    valid_cells = 0

    for row in unique_rows:
        for column in headers:
            value = row[column]

            if not value:
                continue

            if (
                column == "email_address"
                and not valid_email(value)
            ):
                continue

            valid_cells += 1

    quality_score = (
        round(valid_cells / total_cells * 100, 2)
        if total_cells else 0.0
    )

    result = {
        "status": "success",
        "version": VERSION,
        "input_file": source.name,
        "output_file": output.name,
        "rows_read": len(rows),
        "rows_written": len(unique_rows),
        "duplicates_removed": len(rows) - len(unique_rows),
        "columns": headers,
        "blank_cells_by_column": blank_counts,
        "required_fields": required_fields,
        "missing_required_fields": required_missing,
        "invalid_email_count": len(invalid_email_rows),
        "invalid_email_row_numbers": invalid_email_rows,
        "total_cells": total_cells,
        "valid_cells": valid_cells,
        "data_quality_score_percent": quality_score
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)

    with output.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        writer.writeheader()
        writer.writerows(unique_rows)

    report.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )

    return result


def main():
    parser = argparse.ArgumentParser(
        description="CSV cleaning and data quality analysis",
        epilog=(
            "Example: python data_cleaner.py input.csv "
            "--out cleaned.csv --report report.json"
        )
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {VERSION}"
    )

    parser.add_argument("input", help="Input CSV file")

    parser.add_argument(
        "--out",
        default="cleaned_data.csv",
        help="Cleaned CSV output (default: cleaned_data.csv)"
    )

    parser.add_argument(
        "--report",
        default="report.json",
        help="JSON report output (default: report.json)"
    )

    parser.add_argument(
        "--required",
        default=None,
        help=(
            "Comma-separated required columns. "
            "Default: email_address when present"
        )
    )

    args = parser.parse_args()

    required = (
        None if args.required is None
        else [
            item.strip()
            for item in args.required.split(",")
            if item.strip()
        ]
    )

    try:
        result = clean_csv(
            args.input,
            args.out,
            args.report,
            required
        )

        print(json.dumps(result, indent=4))
        return 0

    except (
        OSError,
        ValueError,
        csv.Error,
        UnicodeError
    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
