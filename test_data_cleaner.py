import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from data_cleaner import clean_csv, normalize_header, valid_email


class TestCleaner(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def make_csv(self, content):
        source = self.folder / "input.csv"
        source.write_text(content, encoding="utf-8")
        return source

    def run_cleaner(self, source, required_fields=None):
        return clean_csv(
            source,
            self.folder / "output.csv",
            self.folder / "report.json",
            required_fields
        )

    def test_duplicate_removal(self):
        source = self.make_csv(
            "name,email_address\n"
            "Alex,alex@example.com\n"
            "Alex,alex@example.com\n"
        )
        result = self.run_cleaner(source)
        self.assertEqual(result["duplicates_removed"], 1)
        self.assertEqual(result["rows_written"], 1)

    def test_header_normalization(self):
        self.assertEqual(normalize_header(" Full Name "), "full_name")
        self.assertEqual(normalize_header("Email Address"), "email_address")

    def test_missing_required_field(self):
        source = self.make_csv("name,email_address\nAlex,\n")
        result = self.run_cleaner(source)
        self.assertEqual(
            result["missing_required_fields"]["email_address"], 1
        )

    def test_invalid_email_detection(self):
        source = self.make_csv(
            "name,email_address\nAlex,not-an-email\n"
        )
        result = self.run_cleaner(source)
        self.assertEqual(result["invalid_email_count"], 1)

    def test_valid_email(self):
        self.assertTrue(valid_email("alex@example.com"))

    def test_invalid_email(self):
        self.assertFalse(valid_email("invalid-email"))

    def test_quality_score(self):
        source = self.make_csv(
            "name,email_address\nAlex,alex@example.com\n"
        )
        result = self.run_cleaner(source)
        self.assertEqual(result["data_quality_score_percent"], 100.0)

    def test_duplicate_headers(self):
        source = self.make_csv(
            "Email Address,email_address\n"
            "a@example.com,b@example.com\n"
        )
        with self.assertRaises(ValueError):
            self.run_cleaner(source)

    def test_missing_required_column(self):
        source = self.make_csv("name,city\nAlex,Hyderabad\n")
        with self.assertRaises(ValueError):
            self.run_cleaner(source, ["email_address"])

    def test_json_report_generation(self):
        source = self.make_csv(
            "name,email_address\nAlex,alex@example.com\n"
        )
        self.run_cleaner(source)
        report = self.folder / "report.json"
        self.assertTrue(report.exists())
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "success")

    # M03.2 error-handling tests

    def test_missing_input_file(self):
        missing = self.folder / "missing.csv"
        with self.assertRaises(FileNotFoundError):
            self.run_cleaner(missing)

    def test_input_directory_rejected(self):
        with self.assertRaises(ValueError):
            self.run_cleaner(self.folder)

    def test_input_file_not_overwritten(self):
        source = self.make_csv("name,city\nAlex,Hyderabad\n")
        original = source.read_text(encoding="utf-8")

        with self.assertRaises(ValueError):
            clean_csv(source, source, self.folder / "report.json")

        self.assertEqual(source.read_text(encoding="utf-8"), original)

    def test_output_and_report_must_differ(self):
        source = self.make_csv("name,city\nAlex,Hyderabad\n")
        same_path = self.folder / "same.file"

        with self.assertRaises(ValueError):
            clean_csv(source, same_path, same_path)

    def test_malformed_csv_rejected(self):
        source = self.make_csv(
            "name,email_address\n"
            "Alex,alex@example.com,extra\n"
        )
        with self.assertRaises(ValueError):
            self.run_cleaner(source)

    def test_empty_csv_rejected(self):
        source = self.make_csv("")
        with self.assertRaises(ValueError):
            self.run_cleaner(source)

    def test_cli_missing_file_exit_code(self):
        script = Path(__file__).with_name("data_cleaner.py")
        missing = self.folder / "missing.csv"

        result = subprocess.run(
            [sys.executable, str(script), str(missing)],
            capture_output=True,
            text=True
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("Input file not found", result.stderr)

    def test_cli_version(self):
        script = Path(__file__).with_name("data_cleaner.py")

        result = subprocess.run(
            [sys.executable, str(script), "--version"],
            capture_output=True,
            text=True
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("1.2.0", result.stdout)

    def test_cli_help(self):
        script = Path(__file__).with_name("data_cleaner.py")

        result = subprocess.run(
            [sys.executable, str(script), "--help"],
            capture_output=True,
            text=True
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("--required", result.stdout)


if __name__ == "__main__":
    unittest.main()
