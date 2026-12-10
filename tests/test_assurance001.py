import csv
import io
import unittest
from pathlib import Path

from ragwar_analytics.performance.assurance001 import evaluate

FIXTURE = Path(__file__).resolve().parents[1] / "examples/assurance001/close.csv"


class AssuranceTest(unittest.TestCase):
    def setUp(self):
        self.rows = list(csv.DictReader(io.StringIO(FIXTURE.read_text())))

    def test_batch_and_replay(self):
        report = evaluate(self.rows)
        self.assertEqual((report["processed"], report["reconciled"]), (250, 246))
        self.assertEqual(report["decision"], "held")
        self.assertEqual(set(report["exceptions"]), {"P247", "P248", "P249", "P250"})
        self.assertEqual(report, evaluate(self.rows[::-1]))

    def test_reference_and_clean_close(self):
        for row in self.rows[-4:]:
            row["custody_close"] = row["close"]
        report = evaluate(self.rows)
        self.assertEqual(report["decision"], "ready_for_review")
        first = report["portfolios"][0]
        self.assertEqual(
            first["returns"],
            {"gross": "0.122", "net": "0.111", "benchmark": "0.08", "net_active": "0.031"},
        )
        self.assertFalse(report["exceptions"])

    def test_golden_break_even_when_books_agree(self):
        self.rows[0]["management_fee"] = "0"
        report = evaluate(self.rows)
        self.assertIn("gross_reference", report["exceptions"]["P001"])
        self.assertNotEqual(
            report["input_sha256"],
            evaluate(self.rows[1:] + [dict(self.rows[0], management_fee="21")])["input_sha256"],
        )

    def test_invalid_and_missing_inputs(self):
        for key, value in [
            ("flow_date", "2026-01-16"),
            ("opening", "0"),
            ("management_fee", "NaN"),
            ("transaction_cost", "-1"),
        ]:
            with self.subTest(key=key):
                rows = [dict(row) for row in self.rows]
                rows[0][key] = value
                self.assertIn("P001", evaluate(rows)["exceptions"])
        for rows in [self.rows[:-1], self.rows[:-1] + [self.rows[0]]]:
            with self.assertRaises(ValueError):
                evaluate(rows)
