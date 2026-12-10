"""Validate the transcribed baseline dictionary, not a financial policy approval."""
import json
from pathlib import Path

from ..normalization import digest

SOURCE_SHA256 = "fb50838bf96aacc14adaff8c0de685dd5dc594856c64bf858b450d46ce74e031"
COUNTS = {"Entity_Types": 7, "Performance_Entity": 30,
          "Fund_Characteristics": 68, "Index_Characteristics": 42,
          "Fund_Index_Mapping": 13, "Price_Series": 12,
          "Metrics_Dictionary": 33, "Reference_Codes": 79, "Conventions": 14}
KEYS = {"Entity_Types": ("Entity Type Code",),
        "Metrics_Dictionary": ("Metric ID",),
        "Reference_Codes": ("Code Set", "Code"), "Conventions": ("Topic",)}


def load_catalog(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != "ragwar-dictionary-source-v1" or data.get("source_sha256") != SOURCE_SHA256:
        raise ValueError("Unsupported baseline dictionary")
    sections = data.get("sections")
    if not isinstance(sections, dict) or set(sections) != set(COUNTS):
        raise ValueError("Incorrect dictionary sections")
    for name, count in COUNTS.items():
        records = sections[name]
        if not isinstance(records, list) or len(records) != count:
            raise ValueError(f"Incorrect record count: {name}")
        keys, rows = set(), set()
        for record in records:
            if not isinstance(record, dict) or set(record) != {"source_row", "fields"}:
                raise ValueError("Invalid source record")
            row, fields = record["source_row"], record["fields"]
            if type(row) is not int or row < 2 or row in rows or not isinstance(fields, dict):
                raise ValueError("Invalid source lineage")
            rows.add(row)
            key = tuple(fields.get(k) for k in KEYS.get(name, ("Field ID",)))
            if any(not isinstance(v, str) or not v.strip() for v in key) or key in keys:
                raise ValueError(f"Missing or duplicate dictionary key: {name}")
            keys.add(key)
    return {"catalog": data, "catalog_sha256": digest(data),
            "status": "DRAFT_REFERENCE_UNVERIFIED"}
