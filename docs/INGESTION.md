# Shared ingestion and normalization — research milestone

All source layouts feed a typed normalization interface, not a single mandatory vendor template. Shared CSV framing validates encoding, exact declared headers, row widths and limits. Domain adapters implement normalize_row and return typed records; normalize_csv returns NormalizedBatch with source hash, accepted records and structured errors. Any invalid row prevents records from being released to calculation. Domain-level duplicate, scope and reconciliation gates remain separate.

## Source routes

| Source | Adapter | Consumer |
|---|---|---|
| Existing normalized PE fund cash-flow CSV | FundCashFlowAdapter | ILPA draft fund calculation |
| Bespoke manager/custodian CSV | MappedFundAdapter | Same fund calculation |
| Structured GIPS report transcription CSV | GipsReportAdapter | Report observations/evidence; no calculation yet |
| Existing PE portfolio CSV | portfolio_ingestion | Existing separate investment calculator; uses shared primitives indirectly; full adapter migration pending |
| Native PDFs, Excel workbooks, APIs and database sources | planned | Domain-specific normalization |

A report is an assertion, not a ledger. A notice is an instruction, not evidence of actual settlement. A valuation is not a cash flow. Do not convert reported returns or outstanding commitments to cash-flow events. GIPS reporting profiles and PE calculation methodologies remain distinct.

## Bespoke PE source mappings

Run from repository root:
```bash
python -m performance_engine.private_equity.mapped_ingestion \
  --input examples/private_equity/bespoke.csv \
  --mapping examples/private_equity/bespoke-mapping.json \
  --as-of 2024-06-30 --output /tmp/pe-mapped-evidence.json
```

Mapping JSON identifies source fields, explicit column mappings and constant metadata, stable mapping ID/version and exact activity-code mappings with explicit +1/-1 sign conversion. All canonical fields must be mapped exactly once. Source transaction ID, effective date, category and amount cannot be supplied as constants. Current input dates must be ISO and amounts plain decimal. Unknown categories and missing or unexpected columns fail closed. Extra declared source fields can be retained in the original file but are not consumed by the engine. Source hash, line number, source/normalized category and mapping fingerprint are recorded. Example converts manager-positive funding of 100 to LP-perspective -100 and closing NAV 120 to an unverified multiple of 1.2x. It matches the equivalent canonical CSV result hash.

Only an explicitly mapped, since-inception fund cash-flow export is supported today. Bespoke account statements, notices, transaction descriptions and report layouts may need manual extraction or new adapters. The mapping does not establish the economic meaning, source authenticity, actual settlement, LPA treatment, parent/detail overlap or completeness. No automatic fuzzy mapping or AI-generated mapping approval. An engineer and financial reviewer must approve each source mapping before real use; current mapping status is UNAPPROVED and release remains HOLD.

## GIPS structured report ingestion

```bash
python -m performance_engine.gips_ingestion \
  --input examples/gips/report.csv --output /tmp/gips-report-evidence.json
```

One report extract, subject and reporting currency per file. Profiles: firm (composite or pooled fund), asset owner (total fund, total fund composite or additional composite), UK fiduciary manager (FMP composite). The profile is supplied metadata, not proven applicability. Source locator is a page/table/cell or record reference. The source hash identifies the actual transcription CSV, not the original PDF; original-document linkage, authenticated evidence and extraction review are outstanding.

Observations carry report/organization/subject/series IDs, report as-of date, observation period, metric, currency, return method, fee basis, annualization, unit, value status and source locator. Returns are normalized to decimal fractions (12.4 percent -> 0.124); source values/units are retained. Assets and counts use explicit units; disclosures are text. Missing/not applicable values remain null, never zero. Duplicate keys, inconsistent report identity, unsupported profiles and invalid period/unit/value combinations reject the whole extract. The schema is an initial supported subset, not an exhaustive GIPS reporting data dictionary. No full completeness assessment, matching of benchmark and portfolio observations, return reperformance, formal compliance determination or verifier opinion. Structured observations remain NORMALIZED_UNVERIFIED with independent validation HOLD.

## Next acceptance gates

- Independently approve mappings, source versions and financial definitions. Add report-to-original-document hash linkage, source extraction confidence/review and structured mapping for additional formats.
- Migrate the existing portfolio adapter fully to shared normalization; add ILPA notice and fee/report adapters, raw custody data and explicit settlement reconciliation.
- Connect GIPS observations to matched independently calculated returns, benchmark and disclosure tests; add report completeness/applicability requirements and exception workflow. Do not manufacture underlying transactions from reports.
- Add persistent source and mapping registry, client isolation, version approval and Control Plane enforcement. No real client data in public Git repositories.

Run all regression tests with python -m unittest discover -v. Use unique output paths; commands do not overwrite evidence. All supplied examples are synthetic.
