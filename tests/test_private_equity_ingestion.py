"""Exercise ingestion through the actual ILPA calculator."""
import csv
from datetime import date
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from performance_engine.private_equity.ilpa import CALL, NAV, calculate
from performance_engine.private_equity.ingestion import FIELDS, ingest, main
from tests.test_private_equity_ilpa import AS_OF, GRANULAR, GROSS_UP, flows


def make_row(txid, label, amount, day="2023-07-01", fund="F001",
             allocation="LP001", method="granular", currency="USD"):
    return [fund, allocation, method, currency, txid, day, label, str(amount)]


def encode(rows, fields=FIELDS):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(fields)
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


BASE = [make_row("T1", CALL+"Investments", -100),
        make_row("T2", NAV, 120, "2024-06-30")]


class IngestionTest(unittest.TestCase):
    def test_two_methods_match_direct_calculations(self):
        rows = []
        for method, fixture in [("granular", GRANULAR), ("gross_up", GROSS_UP)]:
            for i, flow in enumerate(flows(fixture)):
                rows.append(make_row(str(i), flow.description, flow.amount,
                                     flow.effective_date.isoformat(), method=method))
        report = ingest(encode(rows), AS_OF)
        self.assertEqual(report["rows_valid"], len(rows))
        self.assertEqual(len(report["groups"]), 2)
        self.assertEqual(report["status"], "HOLD")  # gross-up ambiguity
        for group, fixture in zip(report["groups"], [GRANULAR, GROSS_UP]):
            direct = calculate(group["methodology"], flows(fixture), AS_OF, "USD")
            self.assertEqual(group["result"]["views"], direct["views"])
            self.assertEqual(group["result"]["result_sha256"], direct["result_sha256"])
            self.assertEqual(group["transaction_count"], len(fixture))
        self.assertEqual(report["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")

    def test_funds_and_allocations_are_isolated(self):
        rows = BASE + [make_row("T1", CALL+"Investments", -200, allocation="LP002"),
                       make_row("T2", NAV, 300, "2024-06-30", allocation="LP002")]
        report = ingest(encode(rows), AS_OF)
        self.assertEqual(report["status"], "CALCULATED_UNVERIFIED")
        a, b = report["groups"]
        self.assertEqual(a["result"]["views"]["net_with"]["multiple"], "1.2000000000")
        self.assertEqual(b["result"]["views"]["net_with"]["multiple"], "1.5000000000")

    def test_provenance_is_order_independent_except_raw_source(self):
        a = ingest(encode(BASE), AS_OF)
        b = ingest(encode(list(reversed(BASE))), AS_OF)
        self.assertNotEqual(a["source_sha256"], b["source_sha256"])
        self.assertEqual(a["normalized_sha256"], b["normalized_sha256"])
        self.assertEqual(a["groups"][0]["result"]["result_sha256"],
                         b["groups"][0]["result"]["result_sha256"])
        self.assertEqual(a["groups"][0]["transaction_lineage"][0]["line"], 2)
        self.assertEqual(b["groups"][0]["transaction_lineage"][0]["line"], 3)

    def test_bad_rows_never_call_engine(self):
        cases = [
            BASE + [BASE[0]],
            BASE + [make_row("T3", "Unknown", 1)],
            BASE + [make_row("T3", CALL+"Investments", "NaN")],
            BASE + [make_row("T3", CALL+"Investments", "1e5")],
            BASE + [make_row("T3", CALL+"Investments", -10, "2024-07-01")],
            BASE + [make_row("T3", CALL+"Investments", -10, currency="EUR")],
            BASE + [make_row("T3", NAV, 1, "2024-06-30")],
            BASE[:1],
            [make_row("T1", NAV, -1, "2024-06-30")],
            [],
        ]
        for rows in cases:
            with self.subTest(rows=rows), patch(
                "performance_engine.private_equity.ingestion.calculate"
            ) as engine:
                result = ingest(encode(rows), AS_OF)
                self.assertEqual(result["status"], "REJECTED")
                self.assertTrue(result["errors"])
                self.assertEqual(result["groups"], [])
                engine.assert_not_called()

    def test_invalid_header_encoding_and_row_width(self):
        for raw in [encode(BASE, ("bad",)), b"\xff",
                    encode([BASE[0][:-1]]), encode([BASE[0]+["extra"]])]:
            self.assertEqual(ingest(raw, AS_OF)["status"], "REJECTED")

    def test_valid_input_with_no_irr_is_held(self):
        report = ingest(encode([make_row("T2", NAV, 120, "2024-06-30")]), AS_OF)
        self.assertEqual(report["status"], "HOLD")
        self.assertIsNone(report["groups"][0]["result"]["views"]["net_with"]["irr"])

    def test_cli_persists_evidence_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)/"transactions.csv"
            destination = Path(temp)/"evidence.json"
            source.write_bytes(encode(BASE))
            args = ["--input", str(source), "--as-of", AS_OF.isoformat(),
                    "--output", str(destination)]
            self.assertEqual(main(args), 0)
            saved = destination.read_bytes()
            self.assertEqual(json.loads(saved)["status"], "CALCULATED_UNVERIFIED")
            self.assertEqual(main(args), 1)
            self.assertEqual(destination.read_bytes(), saved)
            source.write_bytes(encode(BASE[:1]))
            rejected = Path(temp)/"rejected.json"
            self.assertEqual(main(args[:-1]+[str(rejected)]), 2)
            self.assertEqual(json.loads(rejected.read_bytes())["status"], "REJECTED")


if __name__ == "__main__":
    unittest.main()
