"""CSV adapter for fund-to-investment records; separate from LP cash flows."""
import argparse
import csv
import io
import json
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from ..normalization import (
    AMOUNT,
    CURRENCY,
    IDENTIFIER,
    MAX_BYTES,
    MAX_ROWS,
    parse_date,
)
from .ilpa import decimal_text, digest
from .portfolio import FMV, INVESTED, InvestmentFlow, calculate_portfolio, classify_portfolio
from .transaction_dictionary import SOURCE_SHA256
from .transaction_dictionary import VERSION as DICTIONARY_VERSION

FIELDS = ("fund_id", "investment_id", "cohort", "currency", "transaction_id",
          "effective_date", "description", "amount")


def ingest_portfolio(raw: bytes, as_of: date) -> dict:
    if type(as_of) is not date or len(raw) > MAX_BYTES:
        raise ValueError("Invalid reporting date or file too large")
    errors: list[dict[str, object]] = []
    report_groups: list[dict[str, object]] = []
    rows_read = 0
    rows_valid = 0

    report = {"schema": "ragwar-pe-portfolio-ingestion-v1",
              "as_of": as_of.isoformat(), "source_sha256": sha256(raw).hexdigest(),
              "pipeline_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "definitions_sha256": SOURCE_SHA256, "dictionary_version": DICTIONARY_VERSION,
              "status": "REJECTED", "release_status": "HOLD_PENDING_INDEPENDENT_VALIDATION",
              "rows_read": 0, "rows_valid": 0, "normalized_sha256": None,
              "groups": report_groups, "errors": errors}
    groups: defaultdict[
        str, list[tuple[InvestmentFlow, str, str, int, str]]
    ] = defaultdict(list)
    seen: set[tuple[str, str, str]] = set()
    canonical: list[list[str]] = []
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        if not reader.fieldnames or len(reader.fieldnames) != len(FIELDS) or set(reader.fieldnames) != set(FIELDS):
            raise ValueError("Invalid portfolio CSV header")
        for row in reader:
            rows_read += 1
            report["rows_read"] = rows_read
            if rows_read > MAX_ROWS:
                raise ValueError("Input exceeds row limit")
            try:
                if None in row or any(row.get(k) is None for k in FIELDS):
                    raise ValueError("Incorrect row width")
                v = {k: row[k].strip() for k in FIELDS}
                if any(not IDENTIFIER.fullmatch(v[k]) for k in ("fund_id", "investment_id", "transaction_id")):
                    raise ValueError("Invalid identifier")
                key = (v["fund_id"], v["investment_id"], v["transaction_id"])
                if key in seen:
                    raise ValueError("Duplicate transaction ID")
                currency = v["currency"].upper()
                if not CURRENCY.fullmatch(currency):
                    raise ValueError("Invalid reporting currency")
                day = parse_date(v["effective_date"])
                label = classify_portfolio(v["description"])
                if day > as_of or (label == FMV and day != as_of):
                    raise ValueError("Invalid transaction or FMV date")
                if v["cohort"] not in ("realized", "unrealized"):
                    raise ValueError("Invalid reporting-date cohort")
                if not AMOUNT.fullmatch(v["amount"]):
                    raise ValueError("Invalid decimal amount")
                amount = Decimal(v["amount"])
                if (label == INVESTED and amount >= 0) or (label != INVESTED and amount < 0):
                    raise ValueError("Invalid fund-perspective amount sign")
                flow = InvestmentFlow(v["investment_id"], day, label, amount, v["cohort"])
                groups[v["fund_id"]].append((flow, currency, v["transaction_id"], reader.line_num, v["description"]))
                seen.add(key)
                canonical.append([*key, currency, v["cohort"], day.isoformat(), label, decimal_text(amount)])
                rows_valid += 1
                report["rows_valid"] = rows_valid
            except ValueError as exc:
                errors.append({"line": reader.line_num, "message": str(exc)})
    except (ValueError, UnicodeError, csv.Error) as exc:
        errors.append({"line": None, "message": str(exc)})
    if not groups:
        errors.append({"message": "No valid portfolio records"})
    for fund, rows in sorted(groups.items()):
        if len({r[1] for r in rows}) != 1:
            errors.append({"fund_id": fund, "message": "Mixed currencies"})
        investments: defaultdict[
            str, list[InvestmentFlow]
        ] = defaultdict(list)
        for investment_flow, *_ in rows:
            investments[investment_flow.investment_id].append(
                investment_flow
            )
        for investment, records in investments.items():
            valuations = [r.amount for r in records if r.description == FMV]
            cohorts = {r.cohort for r in records}
            if (len(cohorts) != 1 or len(valuations) != 1
                or (cohorts == {"realized"} and valuations != [Decimal(0)])
                or not any(r.description == INVESTED for r in records)):
                errors.append({"fund_id": fund, "investment_id": investment,
                                         "message": "Invalid cohort, closing FMV or invested capital"})
    if errors:
        return report
    report["normalized_sha256"] = digest({"as_of": as_of.isoformat(), "rows": sorted(canonical)})
    for fund, rows in sorted(groups.items()):
        ordered = sorted(rows, key=lambda r: (r[0].investment_id, r[2]))
        item: dict[str, object] = {"fund_id": fund, "currency": ordered[0][1], "transaction_count": len(rows),
                "lineage": [{"investment_id": r[0].investment_id, "transaction_id": r[2],
                             "line": r[3], "source_description": r[4],
                             "classified_description": r[0].description} for r in ordered]}
        try:
            result = calculate_portfolio([r[0] for r in ordered], as_of, ordered[0][1])
            item["result"] = result
            item["status"] = ("HOLD" if any(v["status"] == "HOLD" for v in result["cohorts"].values())
                              else "CALCULATED_UNVERIFIED")
        except (ValueError, ArithmeticError) as exc:
            item["status"] = "HOLD"
            errors.append({"fund_id": fund, "message": str(exc)})
        report_groups.append(item)
    report["status"] = ("HOLD" if any(g["status"] == "HOLD" for g in report_groups)
                        else "CALCULATED_UNVERIFIED")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--as-of", type=parse_date, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as source:
            report = ingest_portfolio(source.read(MAX_BYTES + 1), args.as_of)
        with args.output.open("x", encoding="utf-8") as target:
            json.dump(report, target, indent=2, sort_keys=True, allow_nan=False)
            target.write("\n")
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(report["status"])
    return {"CALCULATED_UNVERIFIED": 0, "REJECTED": 2, "HOLD": 3}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
