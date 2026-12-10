"""Shared source normalization contracts; domain validation belongs to adapters."""
from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext
from hashlib import sha256
from typing import Generic, Protocol, TypeVar

MAX_BYTES = 20 * 1024 * 1024
MAX_ROWS = 100_000
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
AMOUNT = re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,6})?")
CURRENCY = re.compile(r"[A-Z]{3}")
ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
T = TypeVar("T")
T_co = TypeVar("T_co", covariant=True)


def parse_date(value: str) -> date:
    if not ISO_DATE.fullmatch(value):
        raise ValueError("Date must be YYYY-MM-DD")
    return date.fromisoformat(value)


def decimal_text(value: Decimal) -> str:
    with localcontext() as ctx:
        ctx.prec = max(40, len(value.as_tuple().digits))
        return "0" if not value else format(value.normalize(), "f")


def digest(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class NormalizationError:
    line: int | None
    stage: str
    message: str


@dataclass(frozen=True)
class NormalizedBatch(Generic[T]):  # noqa: UP046
    schema: str
    source_sha256: str
    rows_read: int
    records: tuple[T, ...]
    errors: tuple[NormalizationError, ...]

    @property
    def accepted(self) -> bool:
        return bool(self.records) and not self.errors


class CsvRecordAdapter(Protocol[T_co]):
    @property
    def schema(self) -> str: ...

    @property
    def fields(self) -> tuple[str, ...]: ...

    def normalize_row(self, row: dict[str, str], line: int) -> T_co: ...


def normalize_csv(raw: bytes, adapter: CsvRecordAdapter[T]) -> NormalizedBatch[T]:  # noqa: UP047
    """Strict UTF-8 CSV framing; no accepted records escape a rejected batch.

    Records preserve domain-specific semantics and line numbers. Source hashes
    identify the actual bytes ingested, not any upstream document named in them.
    """
    errors: list[NormalizationError] = []
    records: list[T] = []
    count = 0
    try:
        if len(raw) > MAX_BYTES:
            raise ValueError("Input exceeds size limit")
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        header = reader.fieldnames
        if header is None or len(header) != len(adapter.fields) or set(header) != set(adapter.fields):
            raise ValueError("CSV header must contain exactly the required fields")
        for row in reader:
            count += 1
            if count > MAX_ROWS:
                raise ValueError("Input exceeds row limit")
            try:
                if None in row or any(row.get(field) is None for field in adapter.fields):
                    raise ValueError("Incorrect number of columns")
                records.append(adapter.normalize_row(
                    {field: row[field].strip() for field in adapter.fields}, reader.line_num))
            except ValueError as exc:
                errors.append(NormalizationError(reader.line_num, "row_validation", str(exc)))
        if not count:
            raise ValueError("No records")
    except (UnicodeError, csv.Error, ValueError) as exc:
        errors.append(NormalizationError(None, "file_validation", str(exc)))
    return NormalizedBatch(adapter.schema, sha256(raw).hexdigest(), count,
                           tuple(records) if not errors else (), tuple(errors))
