"""Regression references transcribed from ILPA v1.1 sample sheets.

Cached workbook values are reference evidence, not human-approved truth.
"""
import unittest
from datetime import date, timedelta
from decimal import Decimal

from performance_engine.private_equity.ilpa import (
    BALANCE,
    CALL,
    DIST,
    DRAW,
    FEES,
    INTEREST,
    NAV,
    REPAY,
    CashFlow,
    calculate,
)

AS_OF = date(2024, 6, 30)
EPOCH = date(1899, 12, 30)
ACCRUED = "Quarter-end Adjustment for Accrued "
G = "Gross Up "
GRANULAR = [
    (44757, DRAW+"Investments", -15000),
    (44757, DRAW+FEES, -300),
    (44757, DRAW+"Working Capital", -700),
    (44835, CALL+INTEREST, -100),
    (44849, DRAW+"Investments", -10000),
    (44849, DRAW+"Working Capital", -500),
    (44880, DRAW+FEES, -700),
    (44880, DRAW+"Working Capital", 700),
    (45017, CALL+"Investments", -15000),
    (45017, CALL+FEES, -1000),
    (45019, REPAY+": Investments", 15000),
    (45019, REPAY+": "+FEES, 1000),
    (45061, CALL+"Investments", -3500),
    (45061, DRAW+"Investments", -500),
    (45061, DRAW+"Working Capital", 500),
    (45108, DIST+"Permanent", 1500),
    (45138, CALL+"Investments", -7000),
    (45138, CALL+FEES, -700),
    (45138, CALL+"Working Capital", -2300),
    (45153, DIST+"Permanent", 2000),
    (45245, CALL+INTEREST, -100),
    (45245, CALL+"Working Capital", 100),
    (45245, CALL+"Investments", -7500),
    (45245, CALL+FEES, -700),
    (45427, CALL+FEES, -700),
    (45427, CALL+"Working Capital", 700),
    (45473, ACCRUED+FEES, 200),
    (45473, ACCRUED+"Interest from Fund-level Subscription Facility", 100),
    (45473, "Quarter-end Adjustment for Carry Allocation", 500),
    (45473, BALANCE, 10500),
    (45473, NAV, 45000),
]
GROSS_UP = [
    (44757, DRAW+"Total Amount", -16000),
    (44834, G+"Management Fees", 300),
    (44835, CALL+"Total Amount", -100),
    (44849, DRAW+"Total Amount", -10500),
    (44926, G+INTEREST, 100),
    (44926, G+"Management Fees", 700),
    (45017, CALL+"Total Amount", -16000),
    (45019, REPAY, 16000),
    (45061, CALL+"Total Amount", -3500),
    (45108, DIST+"Permanent", 1500),
    (45138, CALL+"Total Amount", -10000),
    (45153, DIST+"Permanent", 2000),
    (45199, G+"Management Fees", 700),
    (45245, CALL+"Total Amount", -8200),
    (45291, G+"Management Fees", 700),
    (45291, G+INTEREST, 100),
    (45473, G+"Management Fees", 700),
    (45473, G+"Partnership Expenses", 200),
    (45473, G+INTEREST, 100),
    (45473, G+"Unrealized Carried Interest", 500),
    (45473, BALANCE, 10500),
    (45473, NAV, 45000),
]


def flows(rows):
    return [CashFlow(EPOCH+timedelta(days=d), label, Decimal(a))
            for d, label, a in rows]


class ILPATest(unittest.TestCase):
    def test_granular_workbook_reference(self):
        result = calculate("granular", flows(GRANULAR), AS_OF, "USD")
        expected = [
            (0.44648268818855286, 49300, -34500),
            (0.30038085579872142, 48500, -37800),
            (0.22443059086799624, 59800, -45000),
            (0.16250241398811346, 59100, -48100),
        ]
        for actual, (irr, numerator, denominator) in zip(result["views"].values(), expected):
            self.assertAlmostEqual(float(actual["irr"]), irr, places=7)
            self.assertEqual(Decimal(actual["numerator"]), numerator)
            self.assertEqual(Decimal(actual["signed_denominator"]), denominator)
            self.assertAlmostEqual(float(actual["multiple"]), numerator / -denominator, places=9)

    def test_gross_up_workbook_and_known_exceptions(self):
        views = calculate("gross_up", flows(GROSS_UP), AS_OF, "USD")["views"]
        gross_with = views["gross_with"]
        self.assertIsNone(gross_with["irr"])
        self.assertEqual(gross_with["status"], "HOLD")
        self.assertEqual(len(gross_with["irr_candidates"]), 2)
        self.assertAlmostEqual(float(gross_with["irr_candidates"][0]), 0.4479465075448107, places=7)
        self.assertAlmostEqual(float(gross_with["irr_candidates"][1]), 3283.737511585628, places=4)
        self.assertEqual(Decimal(gross_with["numerator"]), 52600)
        self.assertEqual(Decimal(gross_with["signed_denominator"]), -37800)
        for key, irr, numerator, denominator in [
            ("net_with", 0.30038085579872142, 48500, -37800),
            ("gross_without", 0.2227308213710785, 63100, -48300),
            ("net_without", 0.16240589022636415, 59300, -48300),
        ]:
            actual = views[key]
            self.assertAlmostEqual(float(actual["irr"]), irr, places=7)
            self.assertEqual(Decimal(actual["numerator"]), numerator)
            self.assertEqual(Decimal(actual["signed_denominator"]), denominator)
            self.assertAlmostEqual(float(actual["multiple"]), numerator / -denominator, places=9)
        # Workbook V8 omits balance via mismatched transaction label.
        self.assertNotEqual(Decimal(views["net_without"]["numerator"]), Decimal(48800))

    def test_break_even_and_fee_exclusion(self):
        start = AS_OF-timedelta(days=365)
        rows = [CashFlow(start, CALL+"Investments", Decimal(-100)),
                CashFlow(AS_OF, NAV, Decimal(100))]
        baseline = calculate("granular", rows, AS_OF, "USD")
        self.assertEqual(Decimal(baseline["views"]["gross_with"]["irr"]), 0)
        adjusted = calculate("granular", rows+[CashFlow(start, CALL+FEES, Decimal(-10))], AS_OF, "USD")
        self.assertEqual(baseline["views"]["gross_with"], adjusted["views"]["gross_with"])
        self.assertLess(Decimal(adjusted["views"]["net_with"]["irr"]), 0)

    def test_fingerprints_and_release_hold(self):
        a = calculate("granular", flows(GRANULAR), AS_OF, "USD")
        b = calculate("granular", list(reversed(flows(GRANULAR))), AS_OF, "USD")
        self.assertEqual(a["input_sha256"], b["input_sha256"])
        self.assertEqual(a["result_sha256"], b["result_sha256"])
        changed = list(GRANULAR)
        changed[-1] = (45473, NAV, 45001)
        c = calculate("granular", flows(changed), AS_OF, "USD")
        self.assertNotEqual(a["input_sha256"], c["input_sha256"])
        self.assertNotEqual(a["result_sha256"], c["result_sha256"])
        self.assertEqual(a["implementation_sha256"], c["implementation_sha256"])
        self.assertEqual(a["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")

    def test_reject_unknown_category_and_invalid_nav(self):
        for bad in [
            GRANULAR+[(45473, "unknown category", 1)],
            GRANULAR[:-1],
            GRANULAR+[(45473, NAV, 1)],
            GRANULAR+[(45474, DIST+"Permanent", 1)],
        ]:
            with self.assertRaises(ValueError):
                calculate("granular", flows(bad), AS_OF, "USD")


if __name__ == "__main__":
    unittest.main()
