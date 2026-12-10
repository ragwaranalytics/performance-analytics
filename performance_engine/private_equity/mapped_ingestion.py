"""Explicit mapping for bespoke PE cash-flow exports, without ILPA layout."""
import argparse
import json
import sys
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from ..normalization import AMOUNT, MAX_BYTES, decimal_text, digest, parse_date
from .ingestion import FIELDS, Transaction, ingest, parse_row


@dataclass(frozen=True)
class MappedFundAdapter:
    as_of: date
    mapping: dict
    schema = "ragwar-pe-mapped-csv-v1"

    @property
    def fields(self):
        return tuple(self.mapping["source_fields"])

    def __post_init__(self):
        m = self.mapping
        if not isinstance(m, dict) or set(m) != {"mapping_id", "version", "source_fields", "columns", "constants", "categories"}:
            raise ValueError("Invalid mapping configuration")
        for k in ("mapping_id", "version"):
            if not isinstance(m[k], str) or not m[k].strip():
                raise ValueError("Mapping ID and version required")
        fields, columns, constants, categories = (m[k] for k in ("source_fields", "columns", "constants", "categories"))
        if not isinstance(fields, list) or not fields or any(not isinstance(v, str) or not v for v in fields) or len(set(fields)) != len(fields):
            raise ValueError("Explicit unique source columns required")
        if not all(isinstance(x, dict) for x in (columns, constants, categories)):
            raise ValueError("Invalid mapping dictionaries")
        if set(columns) & set(constants) or set(columns) | set(constants) != set(FIELDS):
            raise ValueError("Map each canonical field exactly once")
        if any(not isinstance(v, str) or v not in fields for v in columns.values()) or len(set(columns.values())) != len(columns):
            raise ValueError("Invalid or reused source column")
        if any(not isinstance(v, str) or not v.strip() for v in constants.values()):
            raise ValueError("Nonempty string constants required")
        if not {"description", "amount", "effective_date", "transaction_id"} <= set(columns):
            raise ValueError("Economic category, amount, effective date and transaction ID must originate from source")
        if not categories:
            raise ValueError("Explicit category mapping required")
        for label, rule in categories.items():
            if not isinstance(label, str) or not label or not isinstance(rule, dict) or set(rule) != {"description", "multiplier"}:
                raise ValueError("Invalid category mapping")
            if not isinstance(rule["description"], str) or not rule["description"].strip() or type(rule["multiplier"]) is not int or rule["multiplier"] not in (-1, 1):
                raise ValueError("Category requires target and explicit sign multiplier")

    def normalize_row(self, row: dict[str, str], line: int) -> Transaction:
        canonical = {k: row[v] for k, v in self.mapping["columns"].items()}
        canonical.update(self.mapping["constants"])
        label = canonical["description"]
        rule = self.mapping["categories"].get(label)
        if rule is None:
            raise ValueError("Unmapped source category")
        if not AMOUNT.fullmatch(canonical["amount"]):
            raise ValueError("Invalid source amount")
        canonical["description"] = rule["description"]
        amount = Decimal(canonical["amount"])
        if rule["multiplier"] == -1:
            amount = amount.copy_negate()
        canonical["amount"] = decimal_text(amount)
        tx = parse_row(canonical, line, self.as_of)
        return replace(tx, source_description=label)


def ingest_mapped(raw: bytes, as_of: date, mapping: dict) -> dict:
    adapter = MappedFundAdapter(as_of, mapping)
    result = ingest(raw, as_of, adapter=adapter)
    result["mapping_id"] = mapping["mapping_id"]
    result["mapping_version"] = mapping["version"]
    result["mapping_sha256"] = digest(mapping)
    result["mapping_adapter_sha256"] = sha256(Path(__file__).read_bytes()).hexdigest()
    result["mapping_status"] = "UNAPPROVED"
    result["source_evidence_status"] = "SETTLEMENT_NOT_INDEPENDENTLY_VERIFIED"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--as-of", type=parse_date, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        mapping = json.loads(args.mapping.read_text(encoding="utf-8"))
        with args.input.open("rb") as source:
            result = ingest_mapped(source.read(MAX_BYTES + 1), args.as_of, mapping)
        with args.output.open("x", encoding="utf-8") as target:
            json.dump(result, target, indent=2, sort_keys=True, allow_nan=False)
            target.write("\n")
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(result["status"])
    return {"CALCULATED_UNVERIFIED": 0, "REJECTED": 2, "HOLD": 3}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
