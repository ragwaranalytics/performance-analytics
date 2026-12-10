"""Strict CSV batch ingestion for the private equity calculation engine.

One file represents one reporting date and contains since-inception,
already allocated cash flows. This is a research pipeline, not release authority.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, DecimalException, localcontext
from hashlib import sha256
from pathlib import Path

from ..normalization import (
    AMOUNT,
    CURRENCY,
    IDENTIFIER,
    MAX_BYTES,
    CsvRecordAdapter,
    normalize_csv,
    parse_date,
)
from .ilpa import BALANCE, NAV, RULES, CashFlow, calculate, decimal_text, digest
from .transaction_dictionary import SOURCE_SHA256, classify
from .transaction_dictionary import VERSION as DICTIONARY_VERSION

SCHEMA = "ragwar-pe-ingestion-v3"
FIELDS = (
    "fund_id", "allocation_id", "methodology", "currency",
    "transaction_id", "effective_date", "description", "amount",
)


@dataclass(frozen=True)
class Transaction:
    line: int
    fund_id: str
    allocation_id: str
    methodology: str
    currency: str
    transaction_id: str
    effective_date: date
    description: str
    amount: Decimal
    source_description: str

    @property
    def group(self) -> tuple[str, str, str]:
        return self.fund_id, self.allocation_id, self.methodology

    def canonical(self) -> dict:
        return {
            "fund_id": self.fund_id, "allocation_id": self.allocation_id,
            "methodology": self.methodology, "currency": self.currency,
            "transaction_id": self.transaction_id,
            "effective_date": self.effective_date.isoformat(),
            "description": self.description, "amount": decimal_text(self.amount),
        }


def parse_row(row: dict, line: int, as_of: date) -> Transaction:
    if None in row or any(row.get(field) is None for field in FIELDS):
        raise ValueError("Incorrect number of columns")
    values = {k: row[k].strip() for k in FIELDS}
    for key in ("fund_id", "allocation_id", "transaction_id"):
        if not IDENTIFIER.fullmatch(values[key]):
            raise ValueError(f"Invalid {key}")
    method = values["methodology"].lower()
    if method not in RULES:
        raise ValueError("Unknown methodology")
    currency = values["currency"].upper()
    if not CURRENCY.fullmatch(currency):
        raise ValueError("Expected a three-letter reporting currency")
    day = parse_date(values["effective_date"])
    if day > as_of:
        raise ValueError("Transaction after reporting date")
    if not AMOUNT.fullmatch(values["amount"]):
        raise ValueError("Amount must be a plain signed decimal (18 integer, 6 fractional digits maximum)")
    amount = Decimal(values["amount"])
    label = classify(method, values["description"])
    if label == NAV and (day != as_of or amount < 0):
        raise ValueError("NAV must be nonnegative and dated as of")
    if (label == BALANCE or label.startswith("Quarter-end Adjustment")) and day != as_of:
        raise ValueError("Closing adjustment must be dated as of")
    return Transaction(line, values["fund_id"], values["allocation_id"],
                       method, currency, values["transaction_id"], day, label, amount, values["description"])


@dataclass(frozen=True)
class FundCashFlowAdapter:
    as_of: date
    schema = SCHEMA
    fields = FIELDS

    def normalize_row(self, row: dict[str, str], line: int) -> Transaction:
        return parse_row(row, line, self.as_of)


def ingest(raw: bytes, as_of: date, *,
           adapter: CsvRecordAdapter[Transaction] | None = None) -> dict:
    """Return a deterministic batch evidence record; never calculate on rejected input."""
    if type(as_of) is not date:
        raise ValueError("Expected a reporting date")
    if len(raw) > MAX_BYTES:
        raise ValueError("Input exceeds size limit")
    errors: list[dict[str, object]] = []
    report_groups: list[dict[str, object]] = []

    report = {
        "schema": SCHEMA, "as_of": as_of.isoformat(),
        "dictionary_version": DICTIONARY_VERSION, "definitions_sha256": SOURCE_SHA256,
        "source_sha256": sha256(raw).hexdigest(),
        "pipeline_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "release_status": "HOLD_PENDING_INDEPENDENT_VALIDATION",
        "status": "REJECTED", "rows_read": 0, "rows_valid": 0,
        "normalized_sha256": None, "groups": report_groups, "errors": errors,
    }
    groups: dict[tuple[str, str, str], list[Transaction]] = {}
    seen: dict[tuple[str, str, str, str], int] = {}
    selected = adapter if adapter is not None else FundCashFlowAdapter(as_of)
    batch = normalize_csv(raw, selected)
    report["adapter_schema"] = batch.schema
    report["normalizer_sha256"] = sha256(Path(__file__).parents[1].joinpath("normalization.py").read_bytes()).hexdigest()
    report["rows_read"] = batch.rows_read
    errors.extend(asdict(error) for error in batch.errors)
    transactions: list[Transaction] = []
    for tx in batch.records:
        transaction_key = (*tx.group, tx.transaction_id)
        if transaction_key in seen:
            errors.append({"line": tx.line, "stage": "row_validation",
                           "message": f"Duplicate transaction_id; first seen on line {seen[transaction_key]}"})
            continue
        seen[transaction_key] = tx.line
        transactions.append(tx)
        groups.setdefault(tx.group, []).append(tx)
    report["rows_valid"] = len(transactions)
    if not transactions and not errors:
        errors.append({"line": None, "stage": "file_validation", "message": "No transaction records"})
    for key, rows in sorted(groups.items()):
        context = {"fund_id": key[0], "allocation_id": key[1], "methodology": key[2]}
        if len({tx.currency for tx in rows}) != 1:
            errors.append({"stage": "group_validation", **context, "message": "Mixed currencies"})
        if sum(tx.description == NAV for tx in rows) != 1:
            errors.append({"stage": "group_validation", **context, "message": "Exactly one closing NAV required"})
    # Whole-file fail-closed: a rejected row could belong to any group.
    if errors:
        return report

    with localcontext() as ctx:
        ctx.prec = 40
        canonical = [tx.canonical() for tx in sorted(
            transactions, key=lambda t: (*t.group, t.transaction_id))]
        report["normalized_sha256"] = digest({"as_of": as_of.isoformat(), "transactions": canonical})
        for key, rows in sorted(groups.items()):
            rows = sorted(rows, key=lambda t: t.transaction_id)
            item: dict[str, object] = {
                "fund_id": key[0], "allocation_id": key[1], "methodology": key[2],
                "currency": rows[0].currency, "transaction_count": len(rows),
                "transaction_lineage": [{"transaction_id": t.transaction_id, "line": t.line,
                                         "source_description": t.source_description,
                                         "classified_description": t.description}
                                        for t in rows],
            }
            try:
                result = calculate(key[2], [CashFlow(t.effective_date, t.description, t.amount)
                                            for t in rows], as_of, rows[0].currency)
                item["result"] = result
                item["status"] = ("HOLD" if any(v["status"] == "HOLD"
                                                for v in result["views"].values())
                                  else "CALCULATED_UNVERIFIED")
            except (ValueError, ArithmeticError, DecimalException) as exc:
                item["status"] = "HOLD"
                errors.append({"stage": "calculation", "fund_id": key[0],
                               "allocation_id": key[1], "methodology": key[2],
                               "message": str(exc)})
            report_groups.append(item)
    report["status"] = ("HOLD" if any(g["status"] == "HOLD" for g in report_groups)
                        else "CALCULATED_UNVERIFIED")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--as-of", required=True, type=parse_date)
    parser.add_argument("--output", required=True, type=Path,
                        help="New JSON evidence file; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        report = ingest(raw, args.as_of)
        encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded)
    except (OSError, ValueError) as exc:
        print(f"Ingestion failed: {exc}", file=sys.stderr)
        return 1
    print(f"{report['status']}: {report['rows_read']} rows, {len(report['groups'])} groups")
    return {"CALCULATED_UNVERIFIED": 0, "REJECTED": 2, "HOLD": 3}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
