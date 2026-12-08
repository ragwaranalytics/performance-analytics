# Ragwar Analytics — phased implementation roadmap

Version 0.1 | 2026-12-07 | Proposed delivery baseline, subject to owner approval.

Principle: deliver independently reviewable increments with explicit entry and exit criteria. A passing engineering test is not independent financial validation, a GIPS opinion or production authorization. No dates, staffing estimates or commercial commitments are assumed. Use synthetic data until approved data-handling controls are demonstrated.

## Baseline
- Draft PR #4: private equity fund and investment performance, CSV ingestion, granular dictionary, synthetic net calculation functions, research evidence and release HOLD.
- Draft PR #5: standalone public client front end, seven services, intent and standards register. No live client calculations or confidential data.
- Preserve separate branches and PRs. Do not merge or deploy without review. Engine changes should build on accepted engine baseline, not the marketing branch.

## Milestones

| ID | Deliverable | Dependencies | Acceptance evidence | Status |
|---|---|---|---|---|
| M0.1 | Business intent and standalone service front end | none | Owner approves positioning, capability claims, service scope; keyboard/mobile/accessibility checks | Draft implemented; review pending |
| M1.1 | Versioned reference inventory and selection screen | M0 baseline | Known IDs/profile/domain checks; UK scope and effective-date flags; deterministic evidence; no approval path | Code and tests committed to PR #4 |
| M1.2 | Source applicability and rule traceability | M1.1 | Full applicable ILPA v2.0 packages and authoritative GIPS editions reviewed; source/version/provision/period/rule mapping; independent reviewer approves references, or records unresolved gaps | Pending |
| M1.3 | Independent performance reference set | M1.2 | Resolve ILPA EX-001–005 or hold affected views; independent workbook or manual reference values; documented precision/tolerance; approved golden hashes | Pending |
| M2.1 | Capital call/distribution notice ingestion | M1.2 | Version-specific field mapping; notice identifiers, original dates, amount/currency and classifications; totals and duplicate checks; legacy vs v2 separation; invalid records rejected | Pending |
| M2.2 | Settlement and capital activity reconciliation | M2.1 | Independent custody/bank/ledger references; matching and partial settlement rules; no due-date substitution; unmatched or ambiguous transactions held | Pending |
| M2.3 | Capital metrics and cross-engine input bridge | M2.2, M1.3 | PIC, DPI, RVPI, TVPI and unfunded commitments under approved definitions and LPA policy; explicit mapping of settled economic activity to existing engine; test no double counting | Pending |
| M3.1 | Capital accounts and NAV reporting | M2.2 | Beginning/ending NAV and period rollforwards, LP/GP/fund scopes, QTD/YTD/since inception, missing vs zero, estimate labels | Pending |
| M3.2 | Fee, expense and incentive allocation verification | M3.1 | Management fees, offsets, carry/clawbacks, expense tiers, related-party and fund-of-funds controls; LPA and accounting evidence; distinguish disclosure checks from contractual recalculation | Pending |
| M3.3 | ILPA reporting outputs and cross-reconciliation | M3.2, M2.3 | Versioned templates, checked totals, traceable outputs and reconciliation to performance data; human review | Pending |
| M4.1 | Traditional performance variance and large-flow policy | M1.2 | Prospectively versioned client policies; external cash/in-kind flow classification; interim valuations where applicable; linked TWR, approved daily-weighted method; separate significant-flow policy and exception gates | Pending |
| M4.2 | Benchmark, alpha and risk analytics | M4.1 | Matched frequency, currency and fee basis; active return vs risk-adjusted alpha; beta, regression diagnostics and uncertainty; zero/insufficient sample controls | Pending |
| M4.3 | Performance attribution and strategy verification | M4.2 | Approved attribution convention, contribution/active-return reconciliation, residuals; independent backtest and cost/bias controls | Pending |
| M5.1 | GIPS compliance assistance workspace | M1.2, M4.1 | Separate firm, asset owner and eligible UK fiduciary manager profiles; applicability, policies, gaps and evidence; no formal verification claim | Pending |
| M5.2 | Independent verification support workflow | M5.1 | Engagement acceptance and independence assessment; risk-based sampling, workpapers, error correction, management representations and authorized report process; human professional approval required | Pending |
| M6.1 | Persistent data and secure client workspace | M2.2, M3.1, M4.1 | Storage design, migrations, least privilege, tenant isolation, backup/restore, approved data exchange, lineage and retention; security tests | Pending |
| M6.2 | Governed AI analysis and Control Plane | M6.1 | Evals for evidence grounding and financial accuracy; AI suggestions separated from calculations; authenticated evidence submission, real policy enforcement, approval/revocation and audit tests | Pending |
| M7.1 | Synthetic end-to-end pilot | M1.3, applicable M2–M6 gates | Independently reviewed reconciliation and financial results, failure scenarios, documented operational/security readiness and release authorization | Pending |
| M7.2 | Scoped client pilot and commercialization | M7.1 | Approved scope, qualified personnel and legal/commercial readiness, privacy/security controls and signed acceptance; no formal verification without verified competence and independence | Pending |

## Delivery sequence
Phase 0: business/website foundation. Phase 1: standards and independent financial references.
Phase 2: private markets capital activity. Phase 3: reporting and fee assurance.
Phase 4: traditional returns, alpha and attribution (may run in parallel after M1.2).
Phase 5: GIPS assistance and verifier support. Phase 6: secure platform and governed AI.
Phase 7: synthetic pilot, then scoped client release.

## Work package contract
Each milestone has an issue or PR, scope and excluded scope, reference/version IDs, input/output contract, failure behavior, independent expected results, CI record, reviewer findings, and a release decision. Status vocabulary: PLANNED, IMPLEMENTED_UNVERIFIED, ENGINEERING_PASSED, INDEPENDENTLY_VALIDATED, AUTHORIZED, RELEASED, HOLD. Record evidence before moving a status; a draft PR is not a release.

## Current action
M1.1 is the initial engineering increment: performance_engine/standards.py and tests/test_standards.py on PR #4. It screens explicit reference selections against domain/profile, stated date and UK CMA scope, produces deterministic evidence, and always retains release HOLD. It is deliberately standalone; existing ingestion does not invoke it automatically. Next M1.2 requires full references and independent approval. M2.1 may be prototyped with synthetic normalized inputs while waiting, but cannot claim template conformity.
