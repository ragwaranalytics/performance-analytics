import unittest
from datetime import date

from performance_engine.standards import CATALOG, assess_reference

START = date(2026, 1, 1)
END = date(2026, 12, 31)


class StandardsTest(unittest.TestCase):
    def assess(self, reference, profile="private_markets", domain="performance", **kwargs):
        return assess_reference(reference, profile=profile, domain=domain,
                                period_start=kwargs.pop("period_start", START),
                                period_end=kwargs.pop("period_end", END), **kwargs)

    def test_unique_catalog_ids(self):
        self.assertEqual(len({r.reference_id for r in CATALOG}), len(CATALOG))

    def test_candidate_not_approval(self):
        result = self.assess("ILPA-PT")
        self.assertEqual(result["selection_status"], "NEEDS_REVIEW")
        self.assertEqual(result["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")

    def test_wrong_domain_and_unknown_reference(self):
        self.assertIn("DOMAIN_MISMATCH", self.assess("ILPA-RT-NEXT")["reasons"])
        self.assertEqual(self.assess("unknown")["selection_status"], "BLOCKED")

    def test_wrong_profile(self):
        self.assertIn("PROFILE_MISMATCH", self.assess("GIPS-V-AO",
                      profile="firm", domain="verification")["reasons"])

    def test_fmp_scope_must_be_explicit(self):
        for scope in (None, False):
            result = self.assess("GIPS-V-FMP", "uk_fiduciary_manager", "verification",
                                 uk_cma_part6=scope)
            self.assertIn("UK_CMA_SCOPE_NOT_ESTABLISHED", result["reasons"])
        result = self.assess("GIPS-V-FMP", "uk_fiduciary_manager", "verification",
                             uk_cma_part6=True)
        self.assertEqual(result["selection_status"], "NEEDS_REVIEW")
        self.assertEqual(result["release_status"], "HOLD_PENDING_INDEPENDENT_VALIDATION")

    def test_period_requires_review(self):
        result = self.assess("GIPS-V-AO", "asset_owner", "verification",
                             period_start=date(2025, 1, 1))
        self.assertIn("PERIOD_PRECEDES_STATED_EFFECTIVE_DATE_REVIEW", result["reasons"])
        with self.assertRaises(ValueError):
            self.assess("ILPA-PT", period_start=END, period_end=START)

    def test_evidence_determinism(self):
        first = self.assess("ILPA-PT")
        self.assertEqual(first, self.assess("ILPA-PT"))
        other = self.assess("ILPA-PT", period_end=date(2026, 6, 30))
        self.assertNotEqual(first["evidence_sha256"], other["evidence_sha256"])


if __name__ == "__main__":
    unittest.main()
