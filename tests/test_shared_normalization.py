import copy
import csv
from datetime import date
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from performance_engine.gips_ingestion import ingest_report
from performance_engine.private_equity.mapped_ingestion import ingest_mapped
from performance_engine.private_equity.ingestion import ingest

ROOT = Path("examples")
AS_OF = date(2024, 6, 30)
GIPS = ROOT / "gips" / "report.csv"
PE = ROOT / "private_equity" / "bespoke.csv"
MAPPING = ROOT / "private_equity" / "bespoke-mapping.json"


class SharedNormalizationTest(unittest.TestCase):
    def test_gips_normalizes_without_inventing_missing_values(self):
        result = ingest_report(GIPS.read_bytes())
        self.assertEqual(result["status"], "NORMALIZED_UNVERIFIED")
        self.assertEqual(result["observations"][0]["value"], "0.124")
        self.assertEqual(result["observations"][1]["value"], "0.1")
        self.assertIsNone(result["observations"][2]["value"])
        self.assertEqual(result["observations"][0]["source_unit"], "percent")
        self.assertEqual(result["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")

    def test_gips_rejects_inconsistent_metadata_and_duplicate(self):
        raw = GIPS.read_bytes()
        lines = raw.splitlines()
        for bad in (raw + lines[1] + b"\n",
                    raw.replace(b"ORG1,firm,composite", b"ORG1,asset_owner,composite", 1),
                    raw.replace(b"percent,present,12.4", b"percent,present,NaN", 1),
                    raw.replace(b"percent,not_reported,,", b"percent,not_reported,0,", 1)):
            with self.subTest(bad=bad):
                result = ingest_report(bad)
                self.assertEqual(result["status"], "REJECTED")
                self.assertEqual(result["observations"], [])

    def test_gips_canonical_hash_independent_of_order_and_units(self):
        raw = GIPS.read_bytes()
        lines = raw.splitlines()
        other = b"\n".join([lines[0], *reversed(lines[1:])]) + b"\n"
        other = other.replace(b"percent,present,12.4", b"decimal,present,0.124")
        self.assertEqual(ingest_report(raw)["normalized_sha256"], ingest_report(other)["normalized_sha256"])

    def test_bespoke_flows_into_existing_calculator(self):
        raw = PE.read_bytes()
        mapping = json.loads(MAPPING.read_text())
        result = ingest_mapped(raw, AS_OF, mapping)
        self.assertEqual(result["status"], "CALCULATED_UNVERIFIED")
        group = result["groups"][0]
        self.assertEqual(group["result"]["views"]["net_with"]["multiple"], "1.2000000000")
        self.assertEqual(group["transaction_lineage"][0]["source_description"], "Investment funding")
        canonical = b"fund_id,allocation_id,methodology,currency,transaction_id,effective_date,description,amount\nFUND-001,LP-001,granular,USD,T1,2023-07-01,Capital Call: Investments,-100\nFUND-001,LP-001,granular,USD,T2,2024-06-30,NAV,120\n"
        self.assertEqual(result["normalized_sha256"], ingest(canonical, AS_OF)["normalized_sha256"])
        self.assertEqual(result["mapping_status"], "UNAPPROVED")
        self.assertEqual(result["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")

    def test_unmapped_category_blocks_entire_batch(self):
        mapping = json.loads(MAPPING.read_text())
        with patch("performance_engine.private_equity.ingestion.calculate") as calculator:
            result = ingest_mapped(PE.read_bytes().replace(b"Investment funding", b"Unknown"), AS_OF, mapping)
            self.assertEqual(result["status"], "REJECTED")
            self.assertEqual(result["groups"], [])
            calculator.assert_not_called()

    def test_invalid_mapping_rejected(self):
        mapping = json.loads(MAPPING.read_text())
        mapping["categories"]["Investment funding"]["multiplier"] = 0
        with self.assertRaises(ValueError):
            ingest_mapped(PE.read_bytes(), AS_OF, mapping)
