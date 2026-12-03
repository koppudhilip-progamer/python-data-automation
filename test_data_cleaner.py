import unittest
import tempfile
from pathlib import Path
from data_cleaner import clean_csv

class TestCleaner(unittest.TestCase):

    def test_duplicate_removal(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            source = p / "input.csv"
            source.write_text(
                "Name,City\nAda,London\nAda,London\nGrace,NY\n"
            )

            result = clean_csv(
                source, p / "out.csv", p / "report.json"
            )

            self.assertEqual(result["rows_read"], 3)
            self.assertEqual(result["rows_written"], 2)
            self.assertEqual(result["duplicates_removed"], 1)

    def test_header_normalization(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            source = p / "input.csv"
            source.write_text("Full Name,City Name\nAda,London\n")

            result = clean_csv(
                source, p / "out.csv", p / "report.json"
            )

            self.assertIn("full_name", result["columns"])
            self.assertIn("city_name", result["columns"])

if __name__ == "__main__":
    unittest.main()
