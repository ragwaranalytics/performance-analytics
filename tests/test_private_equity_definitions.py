from datetime import date
from decimal import Decimal
from pathlib import Path
import unittest
from unittest.mock import patch

from performance_engine.private_equity.ilpa import CALL, DIST, FEES, NAV
from performance_engine.private_equity.ingestion import ingest
from performance_engine.private_equity.portfolio import synthetic_net
from performance_engine.private_equity.portfolio_ingestion import ingest_portfolio
from performance_engine.private_equity.transaction_dictionary import classify
from tests.test_private_equity_ingestion import encode, make_row

AS_OF = date(2024, 6, 30)
SAMPLE = Path("examples/private_equity/investments.csv")


class DefinitionsTest(unittest.TestCase):
    def test_granular_subcategories(self):
        self.assertEqual(classify("granular", CALL+"Placement Agent Fees"), CALL+FEES)
        self.assertEqual(classify("granular", DIST+"Permanent – Income"), DIST+"Permanent")
        self.assertEqual(classify("granular", DIST+"Recallable - Return of Capital"), DIST+"Recallable")
        with self.assertRaises(ValueError):
            classify("gross_up", CALL+"Placement Agent Fees")

    def test_ingestion_retains_source_and_classification(self):
        report = ingest(encode([
            make_row("T1", CALL+"Investments", -100),
            make_row("T2", CALL+"Management Fees", -10),
            make_row("T3", NAV, 120, "2024-06-30"),
        ]), AS_OF)
        group = report["groups"][0]
        self.assertEqual(group["result"]["views"]["gross_with"]["multiple"], "1.2000000000")
        self.assertEqual(group["result"]["views"]["net_with"]["multiple"], "1.0909090909")
        self.assertEqual(group["transaction_lineage"][1]["source_description"], CALL+"Management Fees")
        self.assertEqual(group["transaction_lineage"][1]["classified_description"], CALL+FEES)

    def test_portfolio_aggregation_and_noncash_exclusion(self):
        report = ingest_portfolio(SAMPLE.read_bytes(), AS_OF)
        self.assertEqual(report["status"], "CALCULATED_UNVERIFIED")
        cohorts = report["groups"][0]["result"]["cohorts"]
        self.assertEqual(cohorts["realized"]["gross_moic"], "1.5000000000")
        self.assertEqual(cohorts["unrealized"]["gross_moic"], "1.2000000000")
        self.assertEqual(cohorts["total"]["gross_moic"], "1.3000000000")
        self.assertEqual(cohorts["total"]["gross_irr"], "0.3000000000")
        self.assertEqual(cohorts["total"]["invested_capital"], "300")
        self.assertEqual(cohorts["total"]["fair_market_value"], "240")

    def test_bad_portfolio_batch_never_calculates(self):
        raw = SAMPLE.read_bytes().replace(b",FMV,", b",Bad,", 1)
        # Actual fixture spells out Fair Market Value.
        raw = raw.replace(b",Fair Market Value,", b",Bad,", 1)
        with patch("performance_engine.private_equity.portfolio_ingestion.calculate_portfolio") as engine:
            self.assertEqual(ingest_portfolio(raw, AS_OF)["status"], "REJECTED")
            engine.assert_not_called()

    def test_synthetic_examples(self):
        p, g, n = map(Decimal, ("0.12", "0.10", "0.08"))
        self.assertEqual(synthetic_net(p, g, n, "ratio")["value"], "0.0960000000")
        self.assertEqual(synthetic_net(p, g, n, "spread")["value"], "0.1000000000")
        self.assertEqual(synthetic_net(p, Decimal(0), n, "ratio")["status"], "HOLD")
        negative = synthetic_net(p, Decimal("-0.01"), Decimal("-0.03"), "ratio")
        self.assertEqual(negative["value"], "0.3600000000")
        self.assertEqual(negative["status"], "HOLD")
        self.assertEqual(synthetic_net(Decimal("1.5"), Decimal("1.4"), Decimal("1.2"), "spread")["value"], "1.3000000000")
