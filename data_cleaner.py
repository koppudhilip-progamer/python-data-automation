import csv
import json
import re

def normalize_header(name):
    name = name.strip().lower()
    name = re.sub(r'[^a-z0-9]+', '_', name)
    return name.strip('_')

def clean_csv(source, output, report):
    with open(source, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)

        if not reader.fieldnames:
            raise ValueError("CSV has no headers")

        original = reader.fieldnames
        headers = [normalize_header(h) for h in original]

        if any(not h for h in headers):
            raise ValueError("Empty column name")

        if len(set(headers)) != len(headers):
            raise ValueError("Duplicate column names")

        rows = [
            {
                new: (item.get(old) or "").strip()
                for old, new in zip(original, headers)
            }
            for item in reader
        ]

    unique = []
    seen = set()

    for row in rows:
        key = tuple(row[h] for h in headers)
        if key not in seen:
            seen.add(key)
            unique.append(row)

    blanks = {
        h: sum(not row[h] for row in unique)
        for h in headers
    }

    with open(output, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(unique)

    result = {
        "rows_read": len(rows),
        "rows_written": len(unique),
        "duplicates_removed": len(rows) - len(unique),
        "blank_cells_by_column": blanks,
        "columns": headers,
        "status": "success"
    }

    with open(report, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=4)

    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("--out", default="cleaned_data.csv")
    parser.add_argument("--report", default="report.json")
    args = parser.parse_args()

    print(json.dumps(
        clean_csv(args.input, args.out, args.report),
        indent=4
    ))
