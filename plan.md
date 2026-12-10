# Ragwar Performance Analytics — Master Plan
**Status:** implementation proposal and migration baseline (2026-11-17)  
**Owner:** Ragwar Analytics  
**Destination:** `ragwaranalytics/performance-analytics`  
**Source:** `ragwarfintech/analytics` at `428099c514e03a59db3f10d9f76d973061dac269`

## Mission and commercial positioning
Build deterministic institutional investment performance measurement, portfolio analytics, accounting reconciliation and governed reporting, beginning with independently validated synthetic fixtures. Position Ragwar Tech consulting as cash-flow-first, the analytics platform second, and advanced investment intelligence third. Benchmark against Guardian Performance Solutions (GIPS/performance advisory services) and Xponance/Aapryl (manager research and institutional quantitative analysis); competitive differentiation remains an unvalidated hypothesis until client discovery and measured evidence.

## Portfolio boundaries
- **Ragwar Analytics:** performance engines, attribution, composites, benchmarks, institutional custody reconciliation, risk, governed reporting, enterprise analytics/data engineering.
- **Ragwar Fintech:** BMS and Ethical Investments research remain there; ethical research/valuation screening do not move into this product.
- **Standalone Ragwar Control Plane:** optional, external runtime authority for protected actions. Never embed governance authorization in AI-generated output or return-calculation functions.

## Hard invariants
1. Official calculations derive only from versioned sources, explicit effective-dated policies and tested deterministic algorithms.
2. No missing, duplicate, conflicting or unreconciled accounting input may silently change official numbers.
3. Clearly identify TWR/MWR/Modified Dietz and approximations; report gross/net bases, taxes, fees, FX, currency, benchmark, period and annualization conventions.
4. Avoid double counting accrued/paid, bundled, externally paid and NAV-embedded fees; reject unknown classifications.
5. Composite membership and weighting, Brinson effects, attribution linking and reconciliation residuals follow separately documented methods.
6. AI may explain verified results and help investigate exceptions; AI must not calculate official returns, overwrite evidence or approve its own publication.
7. Protected access, execution and publication require valid independently verified authorization.
8. Do not claim GIPS compliance, verification, regulatory certification, personalized advice or live execution without separately established grounds.

## Architecture
```text
Custody / portfolio accounting / synthetic Excel-CSV / licensed market data
   -> validated, idempotent ingestion + source timestamps + lineage
   -> canonical portfolio holdings, transactions, valuations, cash flows, fee events
   -> reconciliation, exception routing, effective-dated methodology policies
   -> deterministic TWR/MWR, composite and benchmark returns
   -> return contribution, attribution and risk analysis
   -> versioned evidence, human review, disclosures, read-only reporting
   -> optional external Control Plane approval for protected publication
```
Start with typed Python and `Decimal` arithmetic, fast local tests, modular interfaces, DuckDB and/or PostgreSQL only where justified. Keep semantic KPI models and interactive dashboards downstream of authoritative calculations.

## Functional tracks
1. **Data engineering:** CSV/Excel initially; custodial and accounting adapters later. Canonical schema contracts, as-of timestamps, timezones, currencies, batch idempotency, duplicate/late corrections and source lineage.
2. **Operational reconciliation:** holdings, trades, cash, corporate actions, market values, fees; explicit exceptions/thresholds/owners; unresolved material breaks block reporting.
3. **Performance measurement:** valuation-based TWR, Modified Dietz when appropriate, XIRR/MWR, geometrically linked subperiods, gross/net fee treatments, annualization and independent golden fixtures.
4. **Composites/benchmarks:** membership effective dating, weighted composite returns, assignment versions, benchmark constituents and documented disclosures.
5. **Analytics:** contribution versus attribution, Brinson methods, multi-period effect linking, risk/volatility/tracking error and benchmark reconciliation.
6. **UX/AI:** read-only client workspace, interactive charts, drilldown, report exports, source-grounded AI draft explanations; pagination, aggregation and measured latency targets.
7. **Data governance:** glossary, metadata and model registry, methodology IDs, calculation fingerprints, provenance, exception evidence and review history.
8. **Security and economics:** least privilege, encryption, tenant isolation, secrets, backups, runbooks, observability, measured data license/compute/support TCO. Regulatory controls only where applicable.

## Milestones
### P0 — migration and baseline
Import source code and documentation to destination review branch. Preserve source repository unchanged; inventory files and commit history. Restore Excel baseline fixture, verify file hashes, run existing tests, lint and package checks, reconcile migration manifest. Do not declare historical migration complete until original commits are retained or verified via approved Git procedure.

### P1 — Performance Assurance PoC 001
Use synthetic portfolio valuations, dated external flows, mixed fee treatments and benchmark returns. Produce gross/net returns, unresolved-break report, reference calculation reconciliation, calculation fingerprints and reviewable evidence. **Gate:** independent golden fixtures agree within explicit tolerance, failure cases are denied, replay identical, tests pass.

### P2 — institutional reconciliation and ETL
Implement idempotent source adapters, custody/portfolio accounting mapping, exception queues, corrections and lineage. **Gate:** realistic synthetic operational discrepancies with zero silent drops.

### P3 — composites and institutional analytics
Implement effective-dated composite membership, benchmark linkage, attribution and contribution, risk metrics, disclosure review. **Gate:** independent numerical review and transparent residuals.

### P4 — governed client workflows
Read-only portal first; protected publication/tenant access only after external Control Plane integration, independent security review and human authorization.

### P5 — advanced intelligence
Add optional factor analytics, manager evaluation, explainable research and analytics only after core accuracy and governance are established.

## Migration and cutover policy
Source is `ragwarfintech/analytics`, **not** BMS or Ethical Investments. A connector-driven snapshot does **not** preserve commit ancestry. Use a reviewed authorized Git history-preserving migration from source into the destination, without force-pushing over new work, before marking migration done. Restore and hash-check source workbook `data/performance_engine_baseline_2026_jan_apr.xlsx`; binary transfer is separate. Update remotes, CI, secrets, manifests, workflow registrations and documentation only following verified tests and owner approval. Retain original as read-only archive; do not delete it.

## Immediate acceptance checklist
- [ ] All source tracked text files and binary data reconciled against pinned source commit.
- [ ] Historical commits preserved/verified in destination after reviewed migration.
- [ ] `python -m pip install -e '.[dev]'`, `ruff check .`, `pytest -q` completed with recorded results.
- [ ] Independent fixture tests for cash flows, fee edge cases, gross/net, return linking and attribution.
- [ ] Ingestion and reconciliation work items with owners and measurable acceptance criteria.
- [ ] No unauthorized publication; approval evidence isolated from AI generation.

## References
[Original repository](https://github.com/ragwarfintech/analytics) · [GIPS](https://www.gipsstandards.org/) · [Guardian Performance Solutions](https://guardianperformancesolutions.com/) · [Xponance](https://www.xponance.com/) · [Deloitte analytics architecture](https://www.deloitte.com/us/en/what-we-do/capabilities/applied-artificial-intelligence/articles/data-and-analytics-platform.html)
