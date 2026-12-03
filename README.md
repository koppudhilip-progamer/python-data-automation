# Python Data Automation

A lightweight Python CSV cleaning and data quality analysis tool.

## Features

- CSV file processing
- Automatic header normalization
- Duplicate record removal
- Missing value detection
- Required column validation
- Basic email format validation
- Data quality score calculation
- JSON quality reports
- Custom output paths
- Input file overwrite protection
- Clear command-line errors
- Automated unit tests

## Requirements

- Python 3.10 or newer
- No external Python packages

## Installation

    git clone https://github.com/koppudhilip-progamer/python-data-automation.git
    cd python-data-automation

## Usage

Basic:

    python data_cleaner.py sample_data.csv

Custom output:

    python data_cleaner.py sample_data.csv --out cleaned.csv --report report.json

Custom required columns:

    python data_cleaner.py sample_data.csv --required full_name,email_address

Help:

    python data_cleaner.py --help

Version:

    python data_cleaner.py --version

## Testing

    python -m unittest -v

## Project Structure

    python-data-automation/
    ├── data_cleaner.py
    ├── test_data_cleaner.py
    ├── sample_data.csv
    ├── README.md
    └── .gitignore

## Technology

- Python
- CSV and JSON
- Regular expressions
- Argparse
- Unittest

## Limitations

- Email validation checks format only.
- It does not verify whether an email mailbox exists.
- The quality score measures nonblank and valid cells, not overall business correctness.

## Developer

Dhilip Koppu
Diploma ECE Student
India

## Project Purpose

Educational, portfolio and practical Python data automation project.
