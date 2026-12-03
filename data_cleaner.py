import argparse
import csv
import json
import re
from pathlib import Path


def normalize_header(name):
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return name.strip("_")


def valid_email(value):
    """Basic practical email-format check, not mailbox verification."""
    pattern = r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
    if not value or len(value) > 254:
        return False
    return re.fullmatch(pattern, value) is not None


def clean_csv(source, output, report, required_fields=None):
    source = Path(source)
    output = Path(output)
    report = Path(report)


    with source.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV has no header row")

        original_headers = reader.fieldnames
        headers = [normalize_header(h or "") for h in original_headers]

        # Automatically require email only when that column exists.
        if required_fields is None:
            required_fields = (
                ["email_address"] if "email_address" in headers else []
            )

        if any(not h for h in headers):
            raise ValueError("Empty column name found")

        if len(set(headers)) != len(headers):
            raise ValueError("Duplicate column names found")

        rows = []
        for item in reader:
            row = {}
            for old, new in zip(original_headers, headers):
                row[new] = (item.get(old) or "").strip()
            rows.append(row)

    missing_columns = [
        field for field in required_fields if field not in headers
    ]
    if missing_columns:
        raise ValueError(
            "Required columns not found: " + ", ".join(missing_columns)
        )

    # Remove exact duplicate records.
    unique_rows = []
    seen = set()

    for row in rows:
        key = tuple(row[h] for h in headers)
        if key not in seen:
            seen.add(key)
            unique_rows.append(row)

    # Count blank cells and missing required fields.
    blank_counts = {
        h: sum(not row[h] for row in unique_rows)
        for h in headers
    }

    required_missing = {
        h: sum(not row[h] for row in unique_rows)
        for h in required_fields
    }

    # Check email formats when an email column exists.
    invalid_email_count = 0
    invalid_email_rows = []

    if "email_address" in headers:
        for number, row in enumerate(unique_rows, start=2):
            email = row["email_address"]
            if email and not valid_email(email):
                invalid_email_count += 1
                invalid_email_rows.append(number)

    # Quality score: percentage of cells that are nonblank
    # and, for email cells, have a valid basic email format.
    total_cells = len(unique_rows) * len(headers)
    valid_cells = 0

    for row in unique_rows:
        for column in headers:
            value = row[column]
            if not value:
                continue
            if column == "email_address" and not valid_email(value):
                continue
            valid_cells += 1

    quality_score = (
        round(valid_cells / total_cells * 100, 2)
        if total_cells else 0.0
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        writer.writeheader()
        writer.writerows(unique_rows)

    result = {
        "status": "success",
        "input_file": source.name,
        "output_file": output.name,
        "rows_read": len(rows),
        "rows_written": len(unique_rows),
        "duplicates_removed": len(rows) - len(unique_rows),
        "columns": headers,
        "blank_cells_by_column": blank_counts,
        "required_fields": required_fields,
        "missing_required_fields": required_missing,
        "invalid_email_count": invalid_email_count,
        "invalid_email_row_numbers": invalid_email_rows,
        "total_cells": total_cells,
        "valid_cells": valid_cells,
        "data_quality_score_percent": quality_score
    }

    report.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )

    return result


def main():
    parser = argparse.ArgumentParser(
        description="CSV cleaning and data quality analysis"
    )

    parser.add_argument("input", help="Input CSV file")
    parser.add_argument(
        "--out", default="cleaned_data.csv",
        help="Cleaned CSV output"
    )
    parser.add_argument(
        "--report", default="report.json",
        help="JSON quality report"
    )
    parser.add_argument(
        "--required",
        default="email_address",
        help="Comma-separated required columns"
    )

    args = parser.parse_args()
    required = [
        item.strip()
        for item in args.required.split(",")
        if item.strip()
    ]

    try:
        result = clean_csv(
            args.input,
            args.out,
            args.report,
            required
        )
        print(json.dumps(result, indent=4))

    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
