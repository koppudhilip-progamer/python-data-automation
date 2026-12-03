import csv
import json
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
        source = self.make_csv(
            "name,email_address\n"
            "Alex,\n"
        )
        result = self.run_cleaner(source)
        self.assertEqual(
            result["missing_required_fields"]["email_address"], 1
        )

    def test_invalid_email_detection(self):
        source = self.make_csv(
            "name,email_address\n"
            "Alex,not-an-email\n"
        )
        result = self.run_cleaner(source)
        self.assertEqual(result["invalid_email_count"], 1)

    def test_valid_email(self):
        self.assertTrue(valid_email("alex@example.com"))

    def test_invalid_email(self):
        self.assertFalse(valid_email("invalid-email"))

    def test_quality_score(self):
        source = self.make_csv(
            "name,email_address\n"
            "Alex,alex@example.com\n"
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
        source = self.make_csv(
            "name,city\n"
            "Alex,Hyderabad\n"
        )
        with self.assertRaises(ValueError):
            self.run_cleaner(source, ["email_address"])

    def test_json_report_generation(self):
        source = self.make_csv(
            "name,email_address\n"
            "Alex,alex@example.com\n"
        )
        self.run_cleaner(source)
        report = self.folder / "report.json"
        self.assertTrue(report.exists())

        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "success")


if __name__ == "__main__":
    unittest.main()
