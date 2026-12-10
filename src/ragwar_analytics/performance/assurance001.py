"""Reconcile the fixed January 2026 synthetic USD close and emit draft evidence."""

import argparse
import csv
import hashlib
import io
import json
import sys
from decimal import Context, Decimal, DecimalException, localcontext
from pathlib import Path

METHOD = "P1-001/USD/2026-01/v1"
REFERENCE = {
    "gross": Decimal("0.122"),
    "net": Decimal("0.111"),
    "benchmark": Decimal("0.08"),
    "net_active": Decimal("0.031"),
}
RETURN_TOLERANCE = Decimal("0.000001")
CASH_TOLERANCE = Decimal("0.01")
FIELDS = [
    "portfolio",
    "opening",
    "pre_flow",
    "flow",
    "flow_date",
    "close",
    "management_fee",
    "transaction_cost",
    "custody_close",
    "benchmark_open",
    "benchmark_close",
]


def fingerprint(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def inspect_row(row: dict[str, str]) -> dict:
    if set(row) != set(FIELDS) or row["flow_date"] != "2026-01-15":
        raise ValueError("missing fields or unmatched flow valuation date")
    amounts = {k: Decimal(row[k]) for k in FIELDS if k not in ("portfolio", "flow_date")}
    if any(not v.is_finite() for v in amounts.values()):
        raise ValueError("nonfinite financial input")
    for k in ("opening", "pre_flow", "close", "custody_close", "benchmark_open", "benchmark_close"):
        if amounts[k] <= 0:
            raise ValueError(f"{k} must be positive")
    if min(amounts["management_fee"], amounts["transaction_cost"]) < 0:
        raise ValueError("fee amounts must be nonnegative")
    capital = amounts["pre_flow"] + amounts["flow"]
    if capital <= 0:
        raise ValueError("nonpositive post-flow capital")
    first = amounts["pre_flow"] / amounts["opening"]
    net = first * (amounts["close"] / capital) - 1
    gross = first * ((amounts["close"] + amounts["management_fee"]) / capital) - 1
    benchmark = amounts["benchmark_close"] / amounts["benchmark_open"] - 1
    returns = {"gross": gross, "net": net, "benchmark": benchmark, "net_active": net - benchmark}
    residuals = {k: value - REFERENCE[k] for k, value in returns.items()}
    breaks = [f"{k}_reference" for k, v in residuals.items() if abs(v) > RETURN_TOLERANCE]
    cash_break = amounts["close"] - amounts["custody_close"]
    if abs(cash_break) > CASH_TOLERANCE:
        breaks.append("custody_close")
    return {
        "portfolio": row["portfolio"],
        "returns": {k: str(v) for k, v in returns.items()},
        "reference_residuals": {k: str(v) for k, v in residuals.items()},
        "book_minus_custody_usd": str(cash_break),
        "breaks": breaks,
    }


def evaluate(rows: list[dict[str, str]]) -> dict:
    expected = {f"P{i:03}" for i in range(1, 251)}
    if len(rows) != len(expected) or {r.get("portfolio") for r in rows} != expected:
        raise ValueError("expected exactly one row per portfolio P001 through P250")
    rows = sorted(rows, key=lambda r: r["portfolio"])
    details = []
    with localcontext(Context(prec=34)):
        for row in rows:
            try:
                details.append(inspect_row(row))
            except (ValueError, TypeError, DecimalException) as exc:
                details.append({"portfolio": row["portfolio"], "breaks": [str(exc)]})
    exceptions = {r["portfolio"]: r["breaks"] for r in details if r["breaks"]}
    report = {
        "method": METHOD,
        "period": ["2025-12-31", "2026-01-31"],
        "currency": "USD",
        "input_sha256": fingerprint(rows),
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "reference": {k: str(v) for k, v in REFERENCE.items()},
        "return_tolerance": str(RETURN_TOLERANCE),
        "usd_tolerance": str(CASH_TOLERANCE),
        "processed": len(rows),
        "reconciled": len(rows) - len(exceptions),
        "decision": "held" if exceptions else "ready_for_review",
        "exceptions": exceptions,
        "portfolios": details,
    }
    return {**report, "calculation_sha256": fingerprint(report)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        reader = csv.DictReader(io.StringIO(args.fixture.read_text(encoding="utf-8")))
        if reader.fieldnames != FIELDS:
            raise ValueError("unexpected or duplicate CSV columns")
        report = evaluate(list(reader))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"Invalid batch: {exc}\n")
    reconciled = report["reconciled"]
    count = report["processed"]
    print(
        f"{count} processed | {reconciled} reconciled ({100 * reconciled / count:.1f}%) | "
        f"{len(report['exceptions'])} portfolios with exceptions | {report['decision']}",
        file=sys.stderr,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(report["decision"] == "held")


if __name__ == "__main__":
    raise SystemExit(main())
