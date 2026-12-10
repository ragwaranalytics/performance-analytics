import unittest
from datetime import date

from performance_engine.gips_readiness import RULES, Review, assess_readiness, report_section

START, END = date(2025, 1, 1), date(2025, 12, 31)
HASH = "a" * 64


class GipsReadinessTest(unittest.TestCase):
    def assess(self, reviews):
        return assess_readiness("ORG1", START, END, reviews)

    def test_empty_assessment_not_compliant(self):
        report = self.assess([])
        self.assertEqual(report["counts"]["NOT_ASSESSED"], len(RULES))
        self.assertEqual(report["assessment_scope"], "SELECTED_PROVISIONS_ONLY")
        self.assertEqual(report["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")

    def test_evidence_and_gap_are_not_approval(self):
        items = [Review("FIRM-001", "evidence_submitted", (HASH,), "R1", "Scope inventory supplied"),
                 Review("FIRM-005", "gap", (), "R1", "Monitoring process missing"),
                 Review("CALC-002", "not_applicable", (HASH,), "R1", "No private-market composite TWR portfolios identified")]
        report = self.assess(items)
        self.assertEqual(report["counts"]["EVIDENCE_REVIEW_REQUIRED"], 1)
        self.assertEqual(report["counts"]["GAP_RECORDED"], 1)
        self.assertEqual(report["counts"]["APPLICABILITY_REVIEW_REQUIRED"], 1)
        self.assertEqual(report["status"], "READINESS_REVIEW_REQUIRED")
        self.assertEqual(report, self.assess(list(reversed(items))))

    def test_even_all_submitted_remains_hold(self):
        report = self.assess([Review(r.rule_id, "evidence_submitted", (HASH,), "R1", "Submitted") for r in RULES])
        self.assertEqual(report["counts"]["EVIDENCE_REVIEW_REQUIRED"], len(RULES))
        self.assertEqual(report["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")

    def test_reject_unsupported_reviews(self):
        valid = Review("FIRM-001", "evidence_submitted", (HASH,), "R1", "Submitted")
        for items in ([valid, valid],
                      [Review("UNKNOWN", "gap", (), "R1", "Missing")],
                      [Review("FIRM-001", "evidence_submitted", (), "R1", "Missing")],
                      [Review("FIRM-001", "not_applicable", (HASH,), "R1", "Exclude")],
                      [Review("CALC-002", "not_applicable", ("bad",), "R1", "Exclude")],
                      [Review("FIRM-001", "pass", (HASH,), "R1", "Approved")]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                self.assess(items)

    def test_report_routing(self):
        for typ, method, section in (("composite", "twr", 4), ("composite", "mwr", 5),
                                    ("pooled_fund", "twr", 6), ("pooled_fund", "mwr", 7)):
            self.assertEqual(report_section(typ, method), section)
        with self.assertRaises(ValueError):
            report_section("total_fund", "twr")
