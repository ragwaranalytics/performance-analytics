# Universal master data — initial implementation

Baseline: Investment_Performance_Master_Data_Dictionary-entity type.xlsx.
Source SHA-256: fb50838bf96aacc14adaff8c0de685dd5dc594856c64bf858b450d46ce74e031.
The user-supplied workbook remains unchanged. The generated Ragwar_Master_Data_Catalog.json is delivered separately, not embedded in Git. It preserves source field descriptions, row locations, reference codes and conventions; the README is not part of the structured catalog. Load with catalog.load_catalog(Path(...)). Source fingerprint is metadata, not authentication. The catalog loader validates structure and keys, not every semantic definition.

## Adopted draft engineering decisions

- Use universal immutable entity IDs (24 chars); ten entity types. Keep actual, model and backtest flags explicit. Default method is not permission to calculate; a future calculation router must validate metric/method/policy.
- Separate historical entity versions with [effective_from, effective_to); blank end = open-ended. Reject overlapping versions and missing effective parents, cycles and changes of entity type/inception. Existing workbook date conventions must be mapped explicitly, not silently converted.
- Separate composite membership from hierarchy. Multiple distinct composite memberships supported; model/backtest membership rejected in this prototype. Eligibility, discretionary status and full GIPS policies remain future controls.
- PE allocations and investments have a PE fund parent in this initial schema. Complex ownership/fund-of-funds relationships need a separate model.
- Benchmark assignments separate from entity records; reject overlapping primary/risk-free roles. Other roles permit multiple distinct indexes. Index IDs must exist in supplied reference set. No blend calculation or rebalancing yet.
- Replace generic COMPOSITE_AW with COMPOSITE_BMV, COMPOSITE_BMV_WCF or COMPOSITE_AGGREGATE; COMPOSITE_EW is supplemental. Do not infer GIPS compliance from defaults.
- Store commitment, PIC, distributions and NAV as dated observations, not master attributes. Separate valuations, index levels, returns and distributions. Align all series keys with universal entity IDs; index identifiers retain source length.
- Separate portfolio fee basis from index tax/dividend return variant; never equate net total return index with net management fees.
- No fixed minimum observation coverage applied across all metrics; approve metric-specific data quality and estimation policies. No interpolation of missing financial observations.

## Initial deliverables

MD-001 source transcription and catalog loader (JSON supplied separately); MD-002 typed core entity schema; MD-003 in-memory hierarchy, membership and benchmark assignment validation; MD-004 entity CSV normalization through existing normalize_csv. These are partial milestone increments, not all 165 fields implemented, and no persistent master data registry or existing PE/GIPS migration is claimed.

Example:
```python
from pathlib import Path
from performance_engine.master_data.catalog import load_catalog
from performance_engine.master_data.ingestion import ingest_entities

catalog = load_catalog(Path("Ragwar_Master_Data_Catalog.json"))
report = ingest_entities(Path("examples/master_data/entities.csv").read_bytes())
print(report)
```

Run python -m unittest discover -v. All outputs remain draft/independent-validation HOLD. Source records, mappings and review evidence must use approved private storage. Next: fund/share-class and index schema adapters; dated financial observations; benchmark blending and metric registry; integrate validated entities with existing engines; persistence, independent reference checks and governance.
