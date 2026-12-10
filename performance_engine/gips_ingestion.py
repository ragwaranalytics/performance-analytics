"""Structured GIPS report transcription adapter, not a GIPS compliance validator."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, localcontext
from hashlib import sha256
import json
from pathlib import Path
import sys

from .normalization import (
    AMOUNT, CURRENCY, IDENTIFIER, MAX_BYTES, decimal_text, digest,
    normalize_csv, parse_date,
)

SCHEMA = "ragwar-gips-report-v1"
FIELDS = (
    "report_id", "organization_id", "profile", "report_type", "report_as_of",
    "subject_id", "series_id", "period_start", "period_end", "currency",
    "metric", "return_method", "fee_basis", "annualization", "unit",
    "value_status", "value", "source_locator",
)
REPORT_TYPES = {
    "firm": {"composite", "pooled_fund"},
    "asset_owner": {"total_fund", "total_fund_composite", "additional_composite"},
    "uk_fiduciary_manager": {"fmp_composite"},
}
RATE_METRICS = {"reported_return", "benchmark_return", "scheme_relative_return",
                "dispersion", "standard_deviation"}
MONEY_METRICS = {"subject_assets", "organization_assets", "committed_capital",
                 "paid_in_capital", "distributions"}
COUNT_METRICS = {"portfolio_count", "scheme_count"}


@dataclass(frozen=True)
class Observation:
    report_id: str
    organization_id: str
    profile: str
    report_type: str
    report_as_of: str
    subject_id: str
    series_id: str
    period_start: str
    period_end: str
    currency: str
    metric: str
    return_method: str
    fee_basis: str
    annualization: str
    unit: str
    value_status: str
    value: str | None
    source_locator: str
    source_unit: str
    source_value: str
    line: int

    def canonical(self) -> dict:
        return {k: v for k, v in asdict(self).items()
                if k not in ("source_locator", "source_unit", "source_value", "line")}


class GipsReportAdapter:
    schema = SCHEMA
    fields = FIELDS

    def normalize_row(self, row: dict[str, str], line: int) -> Observation:
        for name in ("report_id", "organization_id", "subject_id", "series_id"):
            if not IDENTIFIER.fullmatch(row[name]):
                raise ValueError(f"Invalid {name}")
        profile = row["profile"]
        report_type = row["report_type"]
        if report_type not in REPORT_TYPES.get(profile, set()):
            raise ValueError("Unsupported profile/report type")
        as_of, start, end = map(parse_date, (
            row["report_as_of"], row["period_start"], row["period_end"]))
        if not start <= end <= as_of:
            raise ValueError("Invalid observation period")
        currency = row["currency"].upper()
        if not CURRENCY.fullmatch(currency):
            raise ValueError("Invalid reporting currency")
        metric = row["metric"]
        method, basis, annual = (row[k] for k in (
            "return_method", "fee_basis", "annualization"))
        unit = row["unit"]
        if metric in RATE_METRICS:
            if unit not in ("percent", "decimal"):
                raise ValueError("Rate requires explicit percent or decimal unit")
            if metric in ("reported_return", "benchmark_return", "scheme_relative_return"):
                if method not in ("twr", "mwr", "scheme_relative"):
                    raise ValueError("Explicit return method required")
                if (method == "scheme_relative") != (metric == "scheme_relative_return"):
                    raise ValueError("Scheme-relative observations require distinct metric and method")
                if metric == "scheme_relative_return" and profile != "uk_fiduciary_manager":
                    raise ValueError("Scheme-relative metric requires FMP profile")
                if annual not in ("annualized", "period"):
                    raise ValueError("Explicit return annualization required")
            elif method != "na" or annual not in ("annualized", "period"):
                raise ValueError("Invalid risk metric basis")
            if basis not in ("gross", "net", "net_external_only", "full_gross",
                             "benchmark", "na"):
                raise ValueError("Invalid fee basis")
            if metric == "reported_return" and basis not in (
                    "gross", "net", "net_external_only", "full_gross"):
                raise ValueError("Reported return requires explicit fee basis")
            if metric == "benchmark_return" and basis != "benchmark":
                raise ValueError("Benchmark return requires benchmark basis")
            if metric == "scheme_relative_return" and basis not in ("gross", "net"):
                raise ValueError("Scheme-relative return requires gross or net basis")
        else:
            expected = ("currency" if metric in MONEY_METRICS else
                        "count" if metric in COUNT_METRICS else
                        "text" if metric == "disclosure" else None)
            if expected is None or unit != expected:
                raise ValueError("Unknown metric or incompatible unit")
            if (method, basis, annual) != ("na", "na", "na"):
                raise ValueError("Non-return observation requires na basis fields")
        if not row["source_locator"] or len(row["source_locator"]) > 300:
            raise ValueError("Source page, table, cell or record locator required")
        status = row["value_status"]
        raw_value = row["value"]
        if status not in ("present", "not_reported", "not_applicable"):
            raise ValueError("Invalid value status")
        if status != "present":
            if raw_value:
                raise ValueError("Absent observation must have empty value")
            value = None
        elif unit == "text":
            if not raw_value or len(raw_value) > 16000:
                raise ValueError("Disclosure text required, at most 16000 characters")
            value = raw_value
        else:
            if not AMOUNT.fullmatch(raw_value):
                raise ValueError("Expected plain signed decimal")
            number = Decimal(raw_value)
            if metric in MONEY_METRICS | COUNT_METRICS | {"dispersion", "standard_deviation"} and number < 0:
                raise ValueError("Negative amount not supported for this metric")
            if unit == "count" and number != number.to_integral_value():
                raise ValueError("Count must be integral")
            if unit == "percent":
                with localcontext() as ctx:
                    ctx.prec = 40
                    number /= Decimal(100)
            value = decimal_text(number)
        return Observation(
            row["report_id"], row["organization_id"], profile, report_type,
            as_of.isoformat(), row["subject_id"], row["series_id"], start.isoformat(),
            end.isoformat(), currency, metric, method, basis, annual,
            "decimal" if unit == "percent" else unit, status, value,
            row["source_locator"], unit, raw_value, line,
        )


def ingest_report(raw: bytes) -> dict:
    batch = normalize_csv(raw, GipsReportAdapter())
    errors = [asdict(error) for error in batch.errors]
    records = batch.records
    # One extract per report; report metadata must not drift between rows.
    identity = {(r.report_id, r.organization_id, r.profile, r.report_type,
                 r.report_as_of, r.subject_id, r.currency) for r in records}
    if len(identity) > 1:
        errors.append({"line": None, "stage": "report_validation",
                       "message": "One consistent report identity and reporting currency required"})
    keys = set()
    for r in records:
        key = (r.series_id, r.metric, r.period_start, r.period_end,
               r.return_method, r.fee_basis, r.annualization)
        if key in keys:
            errors.append({"line": r.line, "stage": "report_validation",
                           "message": "Duplicate observation"})
        keys.add(key)
    accepted = batch.accepted and not errors
    normalized = sorted((r.canonical() for r in records), key=digest) if accepted else []
    return {
        "schema": SCHEMA, "source_sha256": batch.source_sha256,
        "adapter_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "normalizer_sha256": sha256(Path(__file__).with_name("normalization.py").read_bytes()).hexdigest(),
        "rows_read": batch.rows_read, "rows_accepted": len(records) if accepted else 0,
        "status": "NORMALIZED_UNVERIFIED" if accepted else "REJECTED",
        "release_status": "HOLD_PENDING_INDEPENDENT_VALIDATION",
        "normalized_sha256": digest({"schema": SCHEMA, "observations": normalized}) if accepted else None,
        "observations": [asdict(r) for r in records] if accepted else [],
        "errors": errors,
        "limitations": ["Structured transcription only; original report not authenticated",
                        "No completeness, compliance or verification determination",
                        "Reported returns are observations, not recalculated returns"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        with args.input.open("rb") as source:
            result = ingest_report(source.read(MAX_BYTES + 1))
        with args.output.open("x", encoding="utf-8") as target:
            json.dump(result, target, indent=2, sort_keys=True, allow_nan=False)
            target.write("\n")
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(result["status"])
    return 0 if result["status"] == "NORMALIZED_UNVERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
