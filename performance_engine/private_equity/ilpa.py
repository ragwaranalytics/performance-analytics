"""ILPA v1.1 sample-based fund/investor performance (research only)."""
from __future__ import annotations

import json
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

VERSION = "ilpa-pt-v1.1-draft-1"
VIEWS = ("gross_with", "net_with", "gross_without", "net_without")
# Each four-character mask maps to VIEWS; N = multiple numerator,
# D = signed denominator, - = excluded. Both N and D enter XIRR.
NAV = "NAV"
DIST = "Distribution: "
CALL = "Capital Call: "
DRAW = "Fund-level Subscription Facility Drawdown: "
REPAY = "Synthetic Distribution: Fund-level Subscription Facility Repayment"
BALANCE = "Gross Up Outstanding Balance from Fund-level Subscription Facility"
CARRY = "Carry / Clawback"
DEEMED = "Deemed GP Contribution from LPs"
FEES = "Management Fees/Partnership Expenses"
INTEREST = "Fund-level Subscription Facility Fees/Interest"
COMMON = {
    NAV: "NNNN", DIST + "Permanent": "NNNN",
    DIST + "Recallable": "NNNN", CARRY: "N-N-",
    BALANCE: "--NN",
}
RULES = {
    "granular": {
        **COMMON,
        CALL + "Investments": "DDDD", CALL + "Working Capital": "DDDD",
        CALL + FEES: "-D-D", CALL + INTEREST: "-D--",
        DRAW + "Investments": "--DD", DRAW + "Working Capital": "--DD",
        DRAW + FEES: "---D", REPAY + ": Investments": "--DD",
        REPAY + ": " + FEES: "---D", DEEMED: "-D-D",
        DIST + "Return of Excess Capital Called: Investments": "DDDD",
        DIST + "Return of Excess Capital Called: " + FEES: "-D-D",
        "Quarter-end Adjustment for Carry Allocation": "N-N-",
        "Quarter-end Adjustment for Accrued Management Fees/Partnership Expenses": "N-N-",
        "Quarter-end Adjustment for Accrued Interest from Fund-level Subscription Facility": "N-NN",
    },
    "gross_up": {
        **COMMON,
        CALL + "Total Amount": "DDDD", DRAW + "Total Amount": "--DD",
        REPAY: "--DD", DIST + "Return of Excess Capital Called": "DDDD",
        "Gross Up Management Fees": "N-N-",
        "Gross Up Partnership Expenses": "N-N-",
        "Gross Up Unrealized Carried Interest": "N-N-",
        "Gross Up Fund-level Subscription Facility Fees/Interest": "N-NN",
    },
}


@dataclass(frozen=True)
class CashFlow:
    effective_date: date
    description: str
    amount: Decimal


def digest(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def decimal_text(value: Decimal) -> str:
    return "0" if not value else format(value.normalize(), "f")


def xirr_roots(flows: dict[date, Decimal]) -> list[float]:
    """Actual/365 XIRR; bounded sign-crossing search in log(1+r).
    
    Diagnostic only: tangential roots or roots outside the grid may be missed.
    """
    pairs = sorted((d, a) for d, a in flows.items() if a)
    if len(pairs) < 2 or not any(a < 0 for _, a in pairs) or not any(a > 0 for _, a in pairs):
        return []
    start = pairs[0][0]
    scale = max(abs(a) for _, a in pairs)
    terms = [((d - start).days / 365, float(a / scale)) for d, a in pairs]

    def npv(x: float) -> float:
        # Scale exponents to avoid overflow without changing the sign or roots.
        exponents = [-x * t for t, _ in terms]
        largest = max(exponents)
        return math.fsum(a * math.exp(e - largest)
                         for e, (_, a) in zip(exponents, terms))

    roots: list[float] = []
    left, fl = -15.0, npv(-15.0)
    for i in range(1, 1201):
        right = -15.0 + i * 0.025
        fr = npv(right)
        root = None
        if fl == 0:
            root = left
        elif fr == 0:
            root = right
        elif (fl < 0) != (fr < 0):
            lo, hi, f_lo = left, right, fl
            for _ in range(64):
                mid = (lo + hi) / 2
                fm = npv(mid)
                if fm == 0:
                    lo = hi = mid
                    break
                if (fm < 0) == (f_lo < 0):
                    lo, f_lo = mid, fm
                else:
                    hi = mid
            root = (lo + hi) / 2
        if root is not None:
            rate = math.expm1(root)
            if not roots or not math.isclose(rate, roots[-1], rel_tol=1e-10, abs_tol=1e-10):
                roots.append(rate)
        left, fl = right, fr
    return roots


def calculate(methodology: str, flows: list[CashFlow], as_of: date,
              currency: str) -> dict:
    """Calculate since-inception fund/investor views, not asset-level returns."""
    if methodology not in RULES:
        raise ValueError("Unknown methodology")
    if len(currency) != 3 or not currency.isascii() or not currency.isalpha() or currency != currency.upper():
        raise ValueError("Expected uppercase three-letter reporting currency")
    rules = {k.casefold(): v for k, v in RULES[methodology].items()}
    if not flows:
        raise ValueError("Cash flows required")
    navs = []
    canonical = []
    buckets: list[defaultdict[date, Decimal]] = [
        defaultdict(Decimal) for _ in VIEWS
    ]
    numerators = [Decimal(0) for _ in VIEWS]
    denominators = [Decimal(0) for _ in VIEWS]
    for flow in flows:
        if type(flow.effective_date) is not date or flow.effective_date > as_of:
            raise ValueError("Invalid effective date")
        if not isinstance(flow.amount, Decimal) or not flow.amount.is_finite():
            raise ValueError("Expected finite Decimal amount")
        label = flow.description.strip().casefold()
        if label not in rules:
            raise ValueError(f"Unsupported transaction description: {flow.description}")
        if label == NAV.casefold():
            navs.append(flow)
        if (
            label == BALANCE.casefold()
            or label.startswith("quarter-end adjustment")
        ) and flow.effective_date != as_of:
            raise ValueError("Closing adjustment must be dated as of")
        canonical.append([flow.effective_date.isoformat(), label, decimal_text(flow.amount)])
        for i, bucket in enumerate(rules[label]):
            if bucket == "N":
                numerators[i] += flow.amount
            elif bucket == "D":
                denominators[i] += flow.amount
            if bucket != "-":
                buckets[i][flow.effective_date] += flow.amount
    if len(navs) != 1 or navs[0].effective_date != as_of or navs[0].amount < 0:
        raise ValueError("Exactly one nonnegative closing NAV is required")
    views = {}
    for i, view in enumerate(VIEWS):
        roots = xirr_roots(buckets[i])
        multiple = (numerators[i] / -denominators[i]
                    if denominators[i] < 0 else None)
        views[view] = {
            "irr": format(roots[0], ".10f") if len(roots) == 1 else None,
            "irr_candidates": [format(r, ".10f") for r in roots],
            "multiple": format(multiple, ".10f") if multiple is not None else None,
            "numerator": decimal_text(numerators[i]),
            "signed_denominator": decimal_text(denominators[i]),
            "status": "CALCULATED_UNVERIFIED" if len(roots) == 1 and multiple is not None else "HOLD",
        }
    payload = {"methodology": methodology, "version": VERSION,
               "as_of": as_of.isoformat(), "currency": currency, "views": views}
    return {**payload,
            "input_sha256": digest({"methodology": methodology, "as_of": as_of.isoformat(),
                                    "currency": currency, "flows": sorted(canonical)}),
            "result_sha256": digest(payload),
            "implementation_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "release_status": "HOLD_PENDING_INDEPENDENT_VALIDATION"}
