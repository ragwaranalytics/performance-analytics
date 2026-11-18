# AGENTS.md — Ragwar Analytics

> Repository guidance for coding agents and human contributors. Scope: investment performance measurement, composites, benchmark analytics, contribution, and attribution. This document describes design decisions and guardrails, **not** a claim of GIPS compliance.

## Mission and boundaries

Build a small, independently verifiable, deterministic investment performance and attribution system. Start with synthetic portfolios and auditable calculations; defer AI narration, broker execution, and enterprise infrastructure. The **Ragwar Control Plane is a separate product**: analytics must function independently, and any eventual protected publication/data-access operations can be governed through an external interface. Do not move financial calculation logic into the Control Plane.

**Invariants**
1. Every official number is reproducible from versioned inputs, explicit methodology, and calculation code.
2. No unexplained reconciliation residual is silently discarded or reclassified as alpha.
3. Accounting events describe what happened; effective-dated policies determine return treatment.
4. Gross/net results and their fee assumptions are always labeled; do not double-count fees already reflected in valuations/NAV.
5. AI may query verified results and draft explanations; it must not invent or overwrite authoritative calculations.
6. Do not claim the software or its outputs are GIPS-compliant merely because formulas pass tests. Firm-level compliance and relevant reporting requirements require separate assessment.

## Authoritative references and hierarchy

- CFA Institute / GIPS Standards, **Guide for Return Attribution Reporting** (October 2026): https://www.gipsstandards.org/wp-content/uploads/2026/10/guide-for-return-attribution-reporting.pdf
- Official GIPS Standards and applicable interpretations/guidance: https://www.gipsstandards.org/
- Requirements hierarchy: binding applicable GIPS requirements > official interpretations/guidance > nonbinding attribution-reporting recommendations > Ragwar internal conventions.
- **Before labeling any rule as required by GIPS**, verify the exact current source, scope, effective date, and provision. The attribution guide is guidance, not itself a new binding standard. Record section/page citations in requirements traceability; do not assume this file substitutes for reading the source.

## Architecture and dependency direction

`accounting inputs -> validated canonical model -> effective-dated policies -> portfolio returns -> composite/benchmark returns -> contribution/attribution -> reconciliation -> reporting/AI`

Cross-cutting: immutable calculation evidence, data lineage, and reproducibility. Keep modules independent with typed contracts; avoid premature service decomposition.

### Core models

- **Portfolio / Composite / Membership**: identifiers, strategy, inclusion/exclusion rules, membership effective dates, discretionary status, composite asset weighting.
- **Valuation**: portfolio, timestamp, fair market value, currency, valuation timing (pre/post flow), accrued income, source/version, NAV inclusion metadata.
- **CashFlow**: amount, sign convention (+ contribution / − withdrawal), effective timestamp, external/internal classification, source, reversal/duplicate identifier.
- **FeeEvent**: category, subtype, manager/mandate, actual/model/estimated, accrued/paid/reversed, effective/recognition/payment timestamps, amount/currency, paid externally vs from portfolio, already-in-NAV flag, source and fee schedule.
- **Benchmark**: identifier, role (primary, attribution, secondary, custom/blended), constituents/weights where needed, effective-dated assignments, methodology/version.
- **CalculationResult**: portfolio/composite, period, gross/net basis, method, policies and versions, input fingerprints, values, status, exceptions, and reconciliation evidence.

Use `Decimal` for financial amounts and calculations; explicit timezone/date and currency conventions. Never silently coerce `bool` into numeric fields, infer missing values, or accept duplicate/conflicting valuations.

## Policy interfaces (separate from event classifications)

- `CashFlowWeightingPolicy`: start/end-of-day, actual timestamp, day count, valuation boundaries, client/portfolio overrides.
- `LargeCashFlowPolicy`: documented threshold, denominator, effective dates, same-day aggregation and gross-vs-net flow logic, required revaluation behavior.
- `ValuationTimingPolicy`: pre/post flow, business/calendar month end, missing valuation handling.
- `FeeTreatmentPolicy`: GROSS and NET reporting bases, manager fee subtypes, transaction costs, custody/admin, taxes, bundled/wrap fees, NAV-embedded costs, externally paid fees, model-vs-actual conventions.
- `ReturnMethodologyPolicy`: valuation-based TWR or approved approximation, subperiod linking, annualization conventions.
- `CompositePolicy`: portfolio membership, asset-weighting, inclusion, gross/net aggregation.
- `AttributionPolicy`: arithmetic/geometric comparison, Brinson variant, interaction handling, cash/FX, benchmark role, linking, residual tolerance.

Policies are validated, immutable once applied, effective-dated, and referenced by identifier/version in every output. Missing or ambiguous fee treatment fails closed rather than defaulting to a convenient result.

## Gross/net and fee treatment

Support **two authoritative GIPS-oriented portfolio/composite return series**: `GROSS` and `NET`. Additional internal views (e.g. net-of-manager-fees or net-of-total-expenses) may exist but must be distinctly labeled and never silently substituted.

- Gross is generally after transaction costs and before investment management fees; net is after applicable investment management fees, including performance-based fees. Custody/administration and bundled-fee handling depend on applicable standards and the documented policy; verify precise treatment before coding defaults.
- Maintain manager-related fees in their **own hierarchy** (base management, performance/incentive, advisory, subadvisory, other), separate from custody, administration, trading, taxes, fund expenses, and platform/wrap fees.
- Fee classification is not the same as return treatment. Handle accrual vs payment once, externally paid fees, embedded NAV expenses, and bundled fees without double counting. A fee event is not automatically an external client cash flow.
- Reconcile gross-to-net differences using actual timing and compounding; do not assume simple subtraction of a monthly percentage always reproduces net returns.

## Performance and composites

- Trade-date accounting and accrued income conventions must be explicit. Value portfolios at required period ends and at policy-defined large external flows where applicable.
- External client flows and fee adjustments have different accounting semantics. Ensure valuation timestamps, beginning/end boundaries, and cash-flow timestamps are consistent.
- Implement daily/subperiod returns, Modified Dietz where appropriate, geometric linking, and annualization with separately tested contracts. Do not call a method 'true TWR' when it approximates within-subperiod flows.
- Check return-domain constraints (e.g. linking factors), empty/zero/negative capital, multiple same-day flows, leap years, and missing period-end valuations.
- Composite calculations require effective-dated membership and documented asset weighting; they are **not** an unweighted average of portfolio returns.

## Attribution and contribution

Keep **return contribution** (sources of absolute portfolio return) separate from **return attribution** (sources of benchmark-relative return). Implement single-period Brinson-Fachler or Brinson-Hood-Beebower only with documented weights/returns and benchmark coverage. For three-effect arithmetic Brinson-Fachler:

- Allocation: `(wp_i - wb_i) * (Rb_i - Rb_total)`
- Selection: `wb_i * (Rp_i - Rb_i)`
- Interaction: `(wp_i - wb_i) * (Rp_i - Rb_i)`

Under the model's assumptions, sum of effects equals arithmetic active return. Define how cash, missing benchmark sectors, currency, derivatives, and fees are handled. Multi-period effects need a documented linking approach (e.g. Carino/Menchero), **not** naive geometric linking of each effect. Do not equate active return with statistically established alpha or treat Brinson return attribution as tracking-error risk attribution.

Attribution must reconcile to the explicitly selected portfolio/composite and benchmark return basis. If a representative portfolio or secondary attribution benchmark is used, identify selection rationale, differences, and reporting disclosures. Store residuals explicitly and block publication when beyond policy tolerance.

## Tests: desired and forbidden behavior

Write tests with independently derived expected values, not expectations copied from the implementation. At minimum cover:

1. No fees => gross equals net; manager fees reduce net only under configured policy; transaction costs affect both as configured.
2. Accrued then paid fee => no duplicate deduction; externally paid fee and NAV-embedded expense => correct treatment, no double count.
3. Bundled fees => explicit policy and documented decomposition; unclassified fee => validation failure.
4. Cash flow exactly on start/end valuation timestamps; same-day aggregated large flows; large flow missing required valuation => fail.
5. Different timing/weighting policies => reproducible, correctly different results; changes do not retroactively rewrite historical outputs.
6. Month-end boundaries, missing/duplicate valuations, nonpositive capital, negative returns, leap days, and invalid annualization inputs.
7. Geometric subperiod/month linking; composite weighting and membership transitions.
8. Attribution effect sum and explicit residual; wrong benchmark/return basis or missing sectors => flagged, not silently accepted.
9. Deterministic reruns produce identical result and provenance fingerprints; unauthorized publication (when integration exists) is denied without bypass.

Keep unit tests fast and independent of live market feeds. Add property-based tests and independently computed fixtures when practical. Existing repository quality gates (ruff, mypy, pytest, coverage/security checks) should be run using the **actual repository configuration**; do not invent passing results.

## Agent working protocol

1. Inspect the current repository structure, tests, and contracts before changing code; **do not assume** this guidance reflects what is already implemented.
2. State the narrow intended change and the financial/accounting assumptions; ask when an ambiguity could materially alter returns.
3. Add or update behavioral tests, including a negative test for a prohibited result, before implementing the smallest change.
4. Keep calculation math deterministic, policies separate, and external governance integration optional.
5. Run available format, lint, type-check, and focused/full test commands; report exact commands, results, skips, and limitations.
6. Never silently modify published results or claim GIPS compliance; document unresolved regulatory/methodological questions with references.
7. In PR descriptions provide: inputs, policy/methodology, numerical fixture, reconciliation, test evidence, and any breaking changes.

## Initial build order

1. Canonical valuations, external flows, fee events, and policy contracts.
2. Gross/net portfolio TWR with configurable cash flow and fee handling.
3. Accounting and gross-to-net reconciliation with evidence.
4. Composite membership/weighting and benchmark contracts.
5. Brinson attribution, contribution, and multi-period linking.
6. Disclosures, report generation, and read-only AI interrogation of validated results.

**Non-goals for Phase 1:** live brokerage, personalized investment recommendations, speculative AI-calculated official figures, comprehensive risk-factor models, enterprise SaaS features, or embedding governance logic into the calculation engine.

## Pull request review standard (v1.0)

- Prefer one independently reviewable, safely mergeable logical change per PR. Target <=200 meaningful changed lines (additions + deletions); <=50 is especially reviewable. At 201-400 lines, explain review strategy. Above 400, split safely or justify an exception. These are advisory thresholds, not automatic merge blockers.
- Exclude generated artifacts and lockfiles from the advisory size metric, but disclose them and review their effects. Tests count as meaningful changes and must not be omitted merely to meet a size target.
- Separate unrelated refactors, feature work, and migrations. Every intermediate merge must remain safe; use compatibility layers or feature flags where needed.
- PR descriptions must identify purpose, risk (low/medium/high), changed boundaries, tests/CI evidence, relevant invariants, rollback strategy, and any size exception.
- High-risk changes require enhanced human review and negative-path tests regardless of size. Do not accept AI-generated changes solely on the basis of green CI.
- Track review turnaround, time to merge, reverts, escaped defects, and change failure rate before changing these thresholds.
- This is an engineering/CI review convention, not a Control Plane runtime authorization policy.

## Enterprise data, analytics and operational requirements (reviewed 2026-11-17)

This section extends, but does not supersede, the performance-specific accounting, GIPS-source hierarchy, fee, cash-flow, and attribution invariants above.

- **Ingestion contracts:** prioritize custodial feeds, portfolio accounting, transaction/corporate-action/valuation/fee data and licensed market data over generic ERP/CRM/HR systems. Each adapter must validate source, schema version, period/as-of timestamp, timezone, currency, event identity, provenance, duplicate/revision and idempotency semantics. Fail rather than infer missing financial facts.
- **Reconciliation and data lineage:** record source-to-canonical mappings, reconciliation totals, material breaks, tolerances, disposition, reviewer and rerun fingerprint. A plausible calculated return is not a substitute for accounting completeness.
- **Semantic metadata:** version a data catalog, KPI/business glossary, benchmark roles, methodology/model registry and report specifications. Semantic/dashboard logic never modifies authoritative financial calculations.
- **Query and presentation:** design paginated, aggregated, drill-down read-only views; benchmark response time, memory, throughput, freshness and concurrency against explicit test workloads. Do not encode an unsupported universal chart limit (such as 5,000–20,000 points) or promise arbitrary real-time latency.
- **Deployment and security:** require least privilege, effective tenant boundaries, encryption, managed secrets, protected action authorization, audit trails, backups and incident runbooks when these features are deployed. Assess regulatory applicability (GIPS, SEC Marketing Rule, GDPR, SOC 2, HIPAA, PCI DSS) specifically; do not treat every listed regime as automatically applicable.
- **Scalability and economics:** remain modular before distribution; benchmark before streaming/horizontal scaling. Measure data-license expense, ingestion/reconciliation workload, cloud consumption, operational support, training and maintainability as total cost of ownership.
- **Testing:** cover duplicate, missing, corrected, late and inconsistent data; unauthorized actions; calculation lineage; reproducible golden numbers; exceptional query volumes; and no silent loss. Record actual test commands and outcomes, never assumed pass status.
- **Phased delivery:** `plan.md` and `docs/requirements.md` describe the proposed scope; neither is proof of implementation. Preserve the independent Ragwar Control Plane boundary. BMS and Ethical Investments remain in `ragwarfintech`; screening/research stubs here are legacy compatibility code only.
