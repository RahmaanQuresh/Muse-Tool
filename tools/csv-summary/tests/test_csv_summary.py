import os
import sys
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..")
)

from csv_summary import format_text, summarize  # noqa: E402


class SummarizeTests(unittest.TestCase):
    def test_numeric_column(self):
        rows = [{"score": "10"}, {"score": "20"}, {"score": ""}]
        (entry,) = summarize(rows, ["score"])
        self.assertEqual(entry["present"], 2)
        self.assertEqual(entry["missing"], 1)
        self.assertTrue(entry["numeric"])
        self.assertEqual(entry["min"], 10)
        self.assertEqual(entry["max"], 20)
        self.assertEqual(entry["mean"], 15)

    def test_text_column_most_common(self):
        rows = [{"city": "Pune"}, {"city": "Goa"}, {"city": "Pune"}]
        (entry,) = summarize(rows, ["city"])
        self.assertFalse(entry["numeric"])
        self.assertEqual(entry["distinct"], 2)
        self.assertEqual(entry["most_common"], "Pune")
        self.assertEqual(entry["most_common_count"], 2)

    def test_thousands_separator_counts_as_numeric(self):
        rows = [{"amount": "1,000"}, {"amount": "2,500"}]
        (entry,) = summarize(rows, ["amount"])
        self.assertTrue(entry["numeric"])
        self.assertEqual(entry["max"], 2500)

    def test_mixed_column_is_not_numeric(self):
        rows = [{"value": "42"}, {"value": "n/a"}]
        (entry,) = summarize(rows, ["value"])
        self.assertFalse(entry["numeric"])

    def test_all_missing_column(self):
        rows = [{"note": ""}, {"note": "  "}]
        (entry,) = summarize(rows, ["note"])
        self.assertEqual(entry["present"], 0)
        self.assertEqual(entry["missing"], 2)
        self.assertNotIn("most_common", entry)

    def test_format_text_mentions_rows_and_columns(self):
        summary = summarize([{"a": "1"}], ["a"])
        text = format_text(summary, 1)
        self.assertIn("1 rows, 1 columns", text)
        self.assertIn("a: 1 present", text)


if __name__ == "__main__":
    unittest.main()
