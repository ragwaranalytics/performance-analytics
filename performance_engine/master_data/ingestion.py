"""Normalized entity CSV ingestion with atomic history validation."""
from dataclasses import asdict, fields
from hashlib import sha256
from pathlib import Path

from ..normalization import digest, normalize_csv, parse_date
from .entities import VERSION, PerformanceEntity, validate_history

FIELDS = tuple(f.name for f in fields(PerformanceEntity))


class EntityAdapter:
    schema = VERSION
    fields = FIELDS

    def normalize_row(self, row, line):
        values = dict(row)
        for key in ("inception_date", "effective_from"):
            values[key] = parse_date(values[key])
        for key in ("effective_to", "termination_date"):
            values[key] = parse_date(values[key]) if values[key] else None
        for key in ("parent_entity_id", "owner_id"):
            values[key] = values[key] or None
        return PerformanceEntity(**values), line


def ingest_entities(raw: bytes) -> dict:
    batch = normalize_csv(raw, EntityAdapter())
    errors = [asdict(e) for e in batch.errors]
    if batch.accepted:
        try:
            validate_history(tuple(entity for entity, _ in batch.records))
        except ValueError as exc:
            errors.append({"line": None, "stage": "history_validation", "message": str(exc)})
    records = []
    if not errors and batch.accepted:
        for entity, line in batch.records:
            values = asdict(entity)
            for name in ("inception_date", "effective_from", "effective_to", "termination_date"):
                values[name] = values[name].isoformat() if values[name] is not None else None
            records.append({"entity": values, "source_line": line})
    canonical = sorted((r["entity"] for r in records), key=lambda x: (x["entity_id"], x["effective_from"]))
    return {"schema": VERSION, "source_sha256": batch.source_sha256,
            "implementation_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "schema_sha256": sha256(Path(__file__).with_name("entities.py").read_bytes()).hexdigest(),
            "normalizer_sha256": sha256(Path(__file__).parents[1].joinpath("normalization.py").read_bytes()).hexdigest(),
            "normalized_sha256": digest(canonical) if records else None,
            "rows_read": batch.rows_read, "records": records, "errors": errors,
            "status": "NORMALIZED_UNVERIFIED" if records else "REJECTED",
            "release_status": "HOLD_PENDING_INDEPENDENT_VALIDATION"}
