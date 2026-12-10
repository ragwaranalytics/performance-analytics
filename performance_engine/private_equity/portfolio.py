"""Separate fund-to-investment calculation domain, ILPA granular definitions v1.1.

Cohort is the investment's status at reporting date, not a classification of
individual cash flows. Partial exits remain in the unrealized cohort until
the investment is fully realized. This is a draft convention requiring approval.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext
from hashlib import sha256
from pathlib import Path

from .ilpa import decimal_text, digest, xirr_roots
from .transaction_dictionary import SOURCE_SHA256, normalize_label

VERSION = "ilpa-portfolio-v1.1-draft-1"
INVESTED = "Invested Capital"
FMV = "Fair Market Value"
REALIZED = (
    "Realized Capital - Income", "Realized Capital - Cash Dividend",
    "Realized Capital - Stock (Shares Distributed to Investors)",
    "Realized Capital - Stock",
)
NONCASH = (
    "Unrealized Capital - Non-Cash Dividend", "Unrealized Capital - PIK",
    "Unrealized Capital - Stock",
)
LABELS = {normalize_label(v): v for v in (INVESTED, FMV, *REALIZED, *NONCASH)}


@dataclass(frozen=True)
class InvestmentFlow:
    investment_id: str
    effective_date: date
    description: str
    amount: Decimal
    cohort: str  # realized or unrealized, as of reporting date


def classify_portfolio(value: str) -> str:
    try:
        return LABELS[normalize_label(value)]
    except KeyError:
        raise ValueError("Unknown portfolio transaction description") from None


def calculate_portfolio(flows: list[InvestmentFlow], as_of: date, currency: str) -> dict:
    if type(as_of) is not date or not flows:
        raise ValueError("Reporting date and investment records required")
    if len(currency) != 3 or not currency.isascii() or not currency.isalpha() or currency != currency.upper():
        raise ValueError("Expected uppercase three-letter reporting currency")
    by_id = defaultdict(list)
    canonical = []
    for row in flows:
        label = classify_portfolio(row.description)
        if not row.investment_id or row.cohort not in ("realized", "unrealized"):
            raise ValueError("Investment ID and reporting-date cohort required")
        if type(row.effective_date) is not date or row.effective_date > as_of:
            raise ValueError("Invalid effective date")
        if not isinstance(row.amount, Decimal) or not row.amount.is_finite():
            raise ValueError("Expected finite Decimal amount")
        # This contract uses fund-perspective signed flows, not raw ledger signs.
        if (label == INVESTED and row.amount >= 0) or (label != INVESTED and row.amount < 0):
            raise ValueError("Investment outflows negative; proceeds and valuations nonnegative")
        if label == FMV and row.effective_date != as_of:
            raise ValueError("Fair market value must be dated as of")
        by_id[row.investment_id].append((row, label))
        canonical.append([row.investment_id, row.cohort, row.effective_date.isoformat(),
                          label, decimal_text(row.amount)])

    for investment, rows in by_id.items():
        cohorts = {row.cohort for row, _ in rows}
        valuations = [row.amount for row, label in rows if label == FMV]
        if len(cohorts) != 1 or len(valuations) != 1:
            raise ValueError(f"{investment}: exactly one cohort and closing FMV required")
        if cohorts == {"realized"} and valuations[0] != 0:
            raise ValueError(f"{investment}: realized cohort requires zero FMV")
        if not any(label == INVESTED for _, label in rows):
            raise ValueError(f"{investment}: invested capital required")

    results: dict[str, dict[str, str | list[str] | None]] = {}
    with localcontext() as ctx:
        ctx.prec = 40
        for cohort in ("realized", "unrealized", "total"):
            rows = [(row, label) for records in by_id.values() for row, label in records
                    if cohort == "total" or row.cohort == cohort]
            if not rows:
                results[cohort] = {"status": "NOT_APPLICABLE"}
                continue
            buckets: defaultdict[date, Decimal] = defaultdict(Decimal)
            invested = proceeds = fmv = Decimal(0)
            for row, label in rows:
                if label in NONCASH:
                    # Already reflected in FMV; not a follow-on or a realized flow.
                    continue
                buckets[row.effective_date] += row.amount
                if label == INVESTED:
                    invested -= row.amount
                elif label == FMV:
                    fmv += row.amount
                else:
                    proceeds += row.amount
            roots = xirr_roots(buckets)
            multiple = (proceeds + fmv) / invested
            results[cohort] = {
                "gross_irr": format(roots[0], ".10f") if len(roots) == 1 else None,
                "irr_candidates": [format(root, ".10f") for root in roots],
                "gross_moic": format(multiple, ".10f"),
                "invested_capital": decimal_text(invested),
                "realized_proceeds": decimal_text(proceeds),
                "fair_market_value": decimal_text(fmv),
                "status": "CALCULATED_UNVERIFIED" if len(roots) == 1 else "HOLD",
            }
    payload = {"version": VERSION, "as_of": as_of.isoformat(), "currency": currency,
               "cohorts": results}
    return {**payload, "input_sha256": digest({"as_of": as_of.isoformat(),
             "currency": currency, "flows": sorted(canonical)}),
            "result_sha256": digest(payload),
            "implementation_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "definitions_sha256": SOURCE_SHA256,
            "release_status": "HOLD_PENDING_INDEPENDENT_VALIDATION"}


def synthetic_net(portfolio_gross: Decimal, fund_gross: Decimal, fund_net: Decimal,
                  method: str) -> dict:
    """Use matching total-portfolio and fee-paying fund metrics, same date/basis.

    Rates are decimal fractions, multiples are unitless. No automatic basis
    selection or application to realized/unrealized subsets.
    """
    if method not in ("ratio", "spread"):
        raise ValueError("Expected ratio or spread")
    if any(not isinstance(v, Decimal) or not v.is_finite()
           for v in (portfolio_gross, fund_gross, fund_net)):
        raise ValueError("Finite Decimal metrics required")
    if method == "ratio" and fund_gross == 0:
        return {"method": method, "value": None, "status": "HOLD",
                "reason": "ZERO_FUND_GROSS"}
    with localcontext() as ctx:
        ctx.prec = 40
        value = (portfolio_gross * fund_net / fund_gross if method == "ratio"
                 else portfolio_gross - (fund_gross - fund_net))
    warnings = []
    if method == "ratio" and (fund_gross < 0 or fund_net < 0):
        warnings.append("NEGATIVE_FUND_METRIC_REVIEW")
    return {"method": method, "value": format(value, ".10f"),
            "status": "HOLD" if warnings else "CALCULATED_UNVERIFIED",
            "warnings": warnings,
            "release_status": "HOLD_PENDING_INDEPENDENT_VALIDATION"}
