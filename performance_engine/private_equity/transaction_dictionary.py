"""Versioned ILPA granular classification; source definitions, January 2025."""
from .ilpa import CALL, DIST, FEES, RULES

VERSION = "ilpa-granular-definitions-v1.1-2025-01"
SOURCE_SHA256 = "d47d9de1a405ecd88d09ef3c4214d9aff8c507ad9e57da11eac72386da142ee9"

# Explicit subcategories, not fuzzy classification. The original label is
# retained in ingestion evidence; each row contributes to only one parent.
SUBCATEGORIES = {
    **{CALL + name: CALL + FEES for name in (
        "Management Fees", "Partnership Expenses", "Placement Agent Fees")},
    **{DIST + "Permanent - " + name: DIST + "Permanent" for name in (
        "Income", "Gain / Loss", "Return of Capital", "Return of Management Fees",
        "Return of Partnership Expenses")},
    **{DIST + "Recallable - " + name: DIST + "Recallable" for name in (
        "Return of Capital", "Return of Management Fees",
        "Return of Partnership Expenses")},
    "Quarter-end Adjustment for Accrued Fees/Interest from Fund-Level Subscription Facility":
        "Quarter-end Adjustment for Accrued Interest from Fund-level Subscription Facility",
}


def normalize_label(value: str) -> str:
    return value.strip().replace("–", "-").replace("—", "-").casefold()


def classify(methodology: str, value: str) -> str:
    if methodology not in RULES:
        raise ValueError("Unknown methodology")
    labels = {normalize_label(k): k for k in RULES[methodology]}
    if methodology == "granular":
        labels.update({normalize_label(k): v for k, v in SUBCATEGORIES.items()})
    try:
        return labels[normalize_label(value)]
    except KeyError:
        raise ValueError("Unknown transaction description for methodology") from None
