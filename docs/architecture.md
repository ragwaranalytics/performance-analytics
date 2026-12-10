# Architecture — Ragwar Performance Analytics

**Status:** proposed target architecture, version 0.2 (2026-12-10). It is a design baseline for review. It does **not** claim that any component is implemented, GIPS-compliant or independently validated. Each component below is marked **[exists]**, **[partial]** or **[proposed]** against the repository as of `786e356`.

Sources of truth that this document derives from and must stay consistent with: [`AGENTS.md`](../AGENTS.md) (guardrails, invariants, required tests), [`docs/requirements.md`](requirements.md) (FR/NFR IDs), [`plan.md`](../plan.md) and [`docs/ROADMAP.md`](ROADMAP.md) (milestones). If this document conflicts with one of those, the conflict is a defect to resolve, not a silent override.

---

## 1. System context

Ragwar Analytics owns deterministic calculation. It does **not** own authorization, ethical research or execution.

```mermaid
flowchart LR
    subgraph Sources["Data sources (untrusted until validated)"]
        S1[Synthetic CSV / Excel fixtures]
        S2[Custodian feeds]
        S3[Portfolio accounting system]
        S4[Licensed market & benchmark data]
        S5[ILPA notices / GIPS report extracts]
    end

    subgraph RA["Ragwar Analytics (this repository)"]
        ENG[Deterministic calculation engine<br/>ingest → reconcile → returns → attribution]
        EVD[(Immutable calculation evidence<br/>inputs · policies · fingerprints)]
        RPT[Read-only reporting & drill-down]
        AI[AI narration — read-only, draft only]
    end

    CP{{Ragwar Control Plane<br/>separate product}}
    RF[[ragwarfintech<br/>BMS · Ethical Investments research]]
    USERS([Reviewers · clients · verifiers])

    Sources --> ENG
    ENG --> EVD
    EVD --> RPT
    EVD -. verified results only .-> AI
    AI -. draft commentary .-> RPT
    RPT -- publication request --> CP
    CP -- signed allow / deny --> RPT
    RPT --> USERS
    RF -. no calculation dependency .- RA
```

Boundary rules:

| Boundary | Rule | Source |
|---|---|---|
| Analytics ↔ Control Plane | Analytics calls an optional port to request publication or protected data access. Deny by default. No calculation logic moves into the Control Plane, and no authorization logic moves into calculations. | AGENTS.md *Mission*; requirements §Original 4 |
| Analytics ↔ ragwarfintech | BMS and Ethical Investments research stay in `ragwarfintech`. `research/` and `screening/` here are legacy compatibility stubs only. | AGENTS.md *Phased delivery*; README |
| Engine ↔ AI | AI reads verified `CalculationResult`s and drafts text. It never writes numbers, evidence or approvals. | Invariant 5 |
| Engine ↔ semantic layer / UI | Dashboards and KPI definitions sit downstream and are read-only. They never modify authoritative results. | FR-09 |

---

## 2. Layered pipeline and dependency direction

Dependencies point **down** this diagram only. A layer may import the layers above it and the cross-cutting kernel, never a layer below it.

```mermaid
flowchart TB
    K["kernel — Decimal / time / currency primitives,<br/>identifiers, errors, fingerprinting"]:::xcut

    L0["L0 ingestion — source adapters, schema versions,<br/>idempotency, duplicate / revision detection"]
    L1["L1 canonical model — Valuation, CashFlow, FeeEvent,<br/>Holding, Transaction, master data (entities, relationships)"]
    L2["L2 policies — effective-dated, immutable, versioned<br/>(weighting, large flow, timing, fee, method, composite, attribution)"]
    L3["L3 reconciliation (inputs) — holdings, cash, fees, valuations;<br/>material breaks → HOLD"]
    L4["L4 portfolio returns — subperiod TWR, Modified Dietz,<br/>MWR, linking, annualization, GROSS + NET series"]
    L5["L5 composites & benchmarks — membership, asset weighting,<br/>benchmark roles & assignments"]
    L6["L6 contribution & attribution — Brinson-Fachler / BHB,<br/>multi-period linking, explicit residual"]
    L7["L7 result reconciliation — gross↔net, attribution↔active return,<br/>tolerance check, publish gate"]
    L8["L8 reporting / semantic layer / AI narration (read-only)"]
    CP{{"Control Plane port (optional, deny by default)"}}

    L0 --> L1 --> L3
    L2 --> L4
    L3 --> L4 --> L5 --> L6 --> L7 --> L8
    L8 -- publish request --> CP
    EV[("evidence store — CalculationResult,<br/>lineage, fingerprints")]:::xcut
    L4 & L5 & L6 & L7 --> EV
    EV --> L8

    classDef xcut fill:#eef,stroke:#669,stroke-dasharray:4 3;
```

Notes:

- **Policies (L2) depend only on the canonical model** (for enums such as `FeeCategory`). They describe treatment and perform no arithmetic. This matches the current `policies/models.py` docstring.
- **Accounting events (L1) describe what happened. Policies (L2) decide return treatment** (Invariant 3). A `FeeEvent` is never implicitly a `CashFlow`.
- **Reconciliation appears twice.** L3 checks accounting completeness *before* calculation. L7 ties results out *after* calculation. A plausible return does not substitute for L3.
- **Enforcement (proposed):** add an `import-linter` "layers" contract in CI so that dependency direction is tested rather than documented. That would be a separate PR, because it adds a dev dependency.

---

## 3. Separation of concerns

| Module (target path under `src/ragwar_analytics/`) | Owns | Must **not** | Today |
|---|---|---|---|
| `kernel/` | Decimal and currency validation, tz-aware time, IDs, canonical JSON, SHA-256 fingerprints | Contain any financial formula | **[partial]** validators are private to `accounting/models.py`; `performance_engine/normalization.py` has `digest`, `decimal_text` |
| `ingestion/` | Adapters (CSV, Excel, custody, ILPA, GIPS extract), schema version, source hash, row lineage, idempotency keys, duplicate/revision handling | Infer missing values; compute returns | **[partial]** `performance_engine/normalization.py`, `gips_ingestion.py`, `private_equity/*ingestion.py`, `master_data/ingestion.py` |
| `accounting/` | Immutable canonical events: `Valuation`, `CashFlow`, `FeeEvent` (+ `Holding`, `Transaction`, `CorporateAction`) | Decide gross/net treatment; coerce `bool` to numbers | **[exists]** `Valuation`, `CashFlow`, `FeeEvent`, fee enums |
| `master_data/` | Portfolio, composite and entity identity; effective-dated relationships | Hold return logic | **[partial]** `performance_engine/master_data/` |
| `policies/` | `PolicyIdentity` (id, version, effective range) and the seven policy contracts | Perform calculations; be mutated after use | **[partial]** weighting, large flow and fee policies exist; valuation timing, return method, composite and attribution policies are proposed |
| `reconciliation/` | Input breaks (holdings, cash, fees, valuations), tolerances, disposition, owner, HOLD status | Reclassify residuals as alpha; drop breaks | **[proposed]** |
| `performance/` | Subperiod returns, Modified Dietz, valuation-based TWR, MWR/XIRR, geometric linking, annualization, gross and net series | Read raw source files; call AI; authorize | **[partial]** `simple_return` only, which uses `float` and is labeled educational |
| `composites/` | Membership resolution, asset weighting (beginning-of-period or beginning + weighted flows), dispersion | Use an unweighted mean by default | **[proposed]** |
| `benchmarks/` | Benchmark identity, role (primary, attribution, secondary, custom/blended), constituents, effective assignments | Silently substitute the benchmark's return basis | **[proposed]** |
| `attribution/` | Contribution (absolute) separated from attribution (relative); Brinson-Fachler / BHB; Carino or Menchero linking; residual | Naively link each effect geometrically; equate active return with alpha | **[proposed]** |
| `private_equity/` | Fund- and investment-level PE performance, ILPA dictionary, capital metrics | Feed notice due dates in as settlement dates | **[partial]** `performance_engine/private_equity/` |
| `risk/` | Ex-post volatility, tracking error, drawdown (phase-gated) | Mix with Brinson return attribution | **[proposed]** stub package |
| `evidence/` | `CalculationResult`, input and policy fingerprints, lineage graph, status vocabulary (HOLD … RELEASED) | Be overwritten; a correction is a new revision | **[proposed]** |
| `standards/` | Reference register, applicability screening, GIPS readiness assessment (always HOLD) | Emit a compliance or verification claim | **[partial]** `performance_engine/standards.py`, `gips_readiness.py` |
| `reporting/` | Report packages, disclosures, exports, semantic KPI definitions | Recalculate or adjust numbers | **[proposed]** stub package |
| `integration/control_plane/` | `PublicationAuthorizer` protocol, deny-by-default adapter, request and decision records | Decide policy itself; accept AI output as authorization | **[proposed]** |
| `ai/` (Phase 5) | Read-only retrieval over verified results; draft labeling | Write to `evidence/`; approve; calculate official figures | **[proposed]**, Phase 5 only |
| `research/`, `screening/` | Legacy compatibility only | Grow; be imported by calculation layers | **[exists]** empty stubs |
| `client_frontend/` (repo root) | Static marketing and assurance site | Perform live client calculations | **[exists]** |

---

## 4. Core domain model

```mermaid
classDiagram
    direction LR
    class PolicyIdentity {
      policy_id: str
      version: int
      effective_from: date
      effective_until: date?
      applies_on(day) bool
    }
    class Valuation {
      event_id, portfolio_id, source_id
      at: datetime(tz)
      market_value: Decimal
      currency: str
      post_flow: bool
    }
    class CashFlow {
      event_id, portfolio_id, source_id
      at: datetime(tz)
      amount: Decimal  (+ contrib / − withdrawal)
      currency: str
      external: bool
    }
    class FeeEvent {
      category: FeeCategory
      state: ACCRUED|PAID|REVERSED
      source: ACTUAL|MODEL|ESTIMATED
      amount: Decimal > 0
      included_in_nav: bool
      paid_externally: bool
      related_event_id: str?
    }
    class Portfolio { portfolio_id, strategy, base_currency, discretionary }
    class Composite { composite_id, strategy, weighting }
    class Membership { portfolio_id, composite_id, effective_from, effective_until }
    class Benchmark { benchmark_id, role, methodology_version, constituents }
    class BenchmarkAssignment { target_id, benchmark_id, role, effective_from }
    class CalculationResult {
      subject_id, period, basis: GROSS|NET
      method, policy_refs[], input_fingerprint
      values, status, exceptions[], residuals[]
      result_fingerprint
    }
    class ReconciliationBreak { kind, amount, tolerance, disposition, owner }

    Portfolio "1" --> "*" Valuation
    Portfolio "1" --> "*" CashFlow
    Portfolio "1" --> "*" FeeEvent
    Composite "1" --> "*" Membership
    Portfolio "1" --> "*" Membership
    BenchmarkAssignment --> Benchmark
    CalculationResult --> PolicyIdentity : references id+version
    CalculationResult --> ReconciliationBreak : carries
    FeeEvent --> FeeEvent : reverses / pays (related_event_id)
```

`Valuation`, `CashFlow`, `FeeEvent` and `PolicyIdentity` exist today. The other classes are proposed.

---

## 5. Calculation run and publication gate

```mermaid
sequenceDiagram
    autonumber
    participant Op as Operator / scheduler
    participant Ing as ingestion
    participant Rec as reconciliation
    participant Pol as policy registry
    participant Perf as performance / composites / attribution
    participant Ev as evidence store
    participant Rep as reporting
    participant CP as Control Plane (external)

    Op->>Ing: load batch (source, schema_version, as_of)
    Ing-->>Ing: validate, dedupe by event_id, hash source
    alt any invalid / unmapped / duplicate-conflict
        Ing-->>Op: reject whole batch (fail closed)
    end
    Ing->>Rec: canonical events + lineage
    Rec-->>Rec: holdings / cash / fee / valuation tie-out
    alt material break
        Rec->>Ev: record break, status = HOLD
    end
    Op->>Pol: resolve policies effective for period
    Pol-->>Perf: immutable policy set (id + version)
    Perf->>Perf: GROSS and NET series, link, aggregate, attribute
    Perf->>Ev: CalculationResult + input / policy / result fingerprints
    Ev-->>Ev: residual ≤ tolerance? else HOLD
    Rep->>Ev: read result (read-only)
    Rep->>CP: request publication (result_fingerprint)
    alt allow (verified signature)
        CP-->>Rep: decision record
        Rep-->>Op: publish immutable package
    else deny / unreachable / no integration
        CP-->>Rep: deny
        Rep-->>Op: withheld — no bypass
    end
```

Determinism contract: the same input fingerprints, policy IDs and versions, and code version produce byte-identical `result_fingerprint`. Corrections create a new revision that references the superseded one. A published package is never edited.

---

## 6. Invariants and where they are enforced

| # | Invariant (AGENTS.md) | Enforcement point | Negative test that must exist |
|---|---|---|---|
| I1 | Every official number is reproducible from versioned inputs, method and code | `evidence/` fingerprints; policies are frozen dataclasses | Rerun produces an identical fingerprint; mutating an input changes it |
| I2 | No unexplained residual is discarded or relabeled as alpha | `reconciliation/`, `attribution/` residual field, L7 gate | Residual above tolerance → HOLD; the residual is never added to selection or interaction |
| I3 | Events describe facts; effective-dated policies decide treatment | `accounting/` has no treatment flags beyond facts; `policies/` resolves by date | Policy v2 effective later does not change a v1-period result |
| I4 | Gross and net are always labeled; fees are not double counted | `CalculationResult.basis`; `FeeTreatmentPolicy` (net ⊇ gross) | Accrued → paid deducts once; NAV-embedded fee is not deducted again; unknown category fails |
| I5 | AI cannot invent or overwrite calculations | `ai/` has read-only access; the evidence store is append-only | AI write path does not exist or raises; drafts are labeled DRAFT |
| I6 | No GIPS-compliance claim from tests | `standards/` and `gips_readiness` always return HOLD | **[exists]** `test_even_all_submitted_remains_hold` |
| I7 | `Decimal` only; tz-aware; no `bool` → numeric; no inferred values | `kernel/` validators at construction | **[exists]** `test_cash_flow_rejects_non_decimal_or_nonfinite_amount`, `test_valuation_requires_explicit_timing_and_timezone` |
| I8 | Missing or ambiguous fee treatment fails closed | `FeeTreatmentPolicy` must classify every observed category | Unclassified or bundled fee without decomposition → validation error |
| I9 | Protected publication requires external authorization | `integration/control_plane/` deny-by-default | No authorizer configured → publish denied; forged decision → denied |
| I10 | Composite ≠ unweighted mean of portfolio returns | `composites/` requires an explicit weighting policy | Equal returns with unequal assets give the asset-weighted answer, not the mean |

---

## 7. Requirements traceability

| Requirement | Module(s) | Roadmap | Current evidence |
|---|---|---|---|
| FR-01 Canonical ledger | `accounting/`, `master_data/`, `kernel/` | P1 | `tests/test_accounting_policy_contracts.py`, `tests/test_master_data.py` |
| FR-02 Ingestion | `ingestion/` | P1–P2, M2.1 | `tests/test_shared_normalization.py`, `tests/test_private_equity_ingestion.py` |
| FR-03 Reconciliation | `reconciliation/`, `evidence/` | P2, M2.2 | none yet |
| FR-04 Returns (TWR, MD, MWR, gross/net) | `performance/`, `policies/` | P1, M4.1 | `tests/test_returns.py` (simple return only) |
| FR-05 Composites | `composites/`, `master_data/` | P3 | none yet |
| FR-06 Contribution and attribution | `attribution/`, `benchmarks/` | P3, M4.3 | none yet |
| FR-07 Risk | `risk/` | P3+, M4.2 | none yet |
| FR-08 Evidence and reporting | `evidence/`, `reporting/` | P1, P4 | partial: deterministic digests in `normalization.py` and `standards.py` |
| FR-09 Semantic layer and UX | `reporting/`, `client_frontend/` | P4 | static site only |
| FR-10 AI assistance | `ai/` | P5, M6.2 | none (deliberately) |
| FR-11 Runbooks | `docs/` | P2+ | `docs/migration-runbook.md` (migration only) |
| PE / ILPA | `private_equity/`, `standards/` | M1.1–M3.3 | `tests/test_private_equity_*.py`, `tests/test_standards.py` |
| GIPS readiness assistance | `standards/` | M5.1 | `tests/test_gips_readiness.py` |

---

## 8. Test architecture

### 8.1 Test layers

```mermaid
flowchart TB
    U["Unit / contract tests<br/>validators, policies, pure formulas"] --> G
    G["Golden fixture tests<br/>independently derived expected values<br/>(hand / spreadsheet calc, stated tolerance)"] --> P
    P["Property-based tests<br/>linking associativity, Brinson effect sum,<br/>zero-fee gross == net, order independence"] --> N
    N["Negative / fail-closed tests<br/>missing, duplicate, conflicting, late, unauthorized"] --> E
    E["End-to-end synthetic pipeline<br/>ingest → reconcile → returns → attribution → evidence → publish denied"] --> D
    D["Determinism / replay<br/>identical fingerprints across reruns and Python 3.12 / 3.13"]
```

Rules: expected values are never copied from the implementation output. Fixtures record who derived them, how, and at what tolerance. Tests make no live-market or network calls. CI runs `ruff check .` and `python -m pytest -q` on 3.12 and 3.13 (`.github/workflows/python-quality.yml`). Mypy is not in CI yet; adding it is proposed.

### 8.2 Required behavioral tests (AGENTS.md §Tests) → planned location

| AGENTS # | Behavior | Planned test module | Status |
|---|---|---|---|
| 1 | No fees ⇒ gross == net; manager fees reduce net only; transaction costs per policy | `tests/performance/test_gross_net.py` | net ⊇ gross contract exists; calculation pending |
| 2 | Accrued → paid deducted once; externally paid; NAV-embedded, no double count | `tests/performance/test_fee_treatment.py` | reversal-reference contract exists |
| 3 | Bundled fee needs decomposition; unclassified fee ⇒ failure | `tests/policies/test_fee_policy.py` | pending |
| 4 | Flow on start/end boundary; same-day aggregation; large flow without valuation ⇒ fail | `tests/performance/test_cash_flow_timing.py` | large-flow threshold validation exists |
| 5 | Different timing policies ⇒ reproducible, different results; no retroactive rewrite | `tests/performance/test_policy_effective_dating.py` | `effective_until` exclusivity exists |
| 6 | Month-end, missing/duplicate valuation, nonpositive capital, negative returns, leap day, bad annualization | `tests/performance/test_boundaries.py` | nonpositive start value exists |
| 7 | Geometric linking; composite weighting and membership transitions | `tests/performance/test_linking.py`, `tests/composites/` | pending |
| 8 | Attribution effect sum + residual; wrong basis or missing sector ⇒ flagged | `tests/attribution/test_brinson.py` | pending |
| 9 | Deterministic rerun fingerprints; unauthorized publication denied | `tests/evidence/test_replay.py`, `tests/integration/test_publication_gate.py` | digest-order independence exists for GIPS ingest |

### 8.3 Reference golden fixture (for review, P1)

This is a single-period Brinson-Fachler check that a reviewer can verify by hand. Total benchmark return R_b = 0.6·0.05 + 0.4·0.02 = 0.038. Total portfolio return R_p = 0.7·0.06 + 0.3·0.01 = 0.045.

| Sector | w_p | w_b | R_p | R_b | Allocation (w_p−w_b)(R_b−R_b,tot) | Selection w_b(R_p−R_b) | Interaction (w_p−w_b)(R_p−R_b) |
|---|---|---|---|---|---|---|---|
| Equity | 0.70 | 0.60 | 0.06 | 0.05 | 0.10 × 0.012 = 0.0012 | 0.60 × 0.01 = 0.0060 | 0.10 × 0.01 = 0.0010 |
| Bonds | 0.30 | 0.40 | 0.01 | 0.02 | −0.10 × −0.018 = 0.0018 | 0.40 × −0.01 = −0.0040 | −0.10 × −0.01 = 0.0010 |
| **Total** | 1.00 | 1.00 | 0.045 | 0.038 | **0.0030** | **0.0020** | **0.0020** |

The effects sum to 0.0070, which equals the active return 0.045 − 0.038, so the residual is exactly 0 under `Decimal`. The negative companion test: drop the Bonds row from the benchmark and expect a "missing sector" exception, not a result.

---

## 9. Directory structure

### 9.1 Current (as of `786e356`)

```text
performance-analytics/
├── AGENTS.md  README.md  plan.md  pyproject.toml
├── .github/            PR template, CI: python-quality, private-equity-ci, pr-size-advisory
├── client_frontend/    static site (no live calculations)
├── data/               baseline Excel workbook (binary fixture)
├── docs/               requirements, roadmap, standards register, PE methodology, this file
├── examples/           synthetic CSV/JSON: gips, master_data, private_equity
├── manifests/ policies/  Control Plane placeholders (README only)
├── performance_engine/   ← top-level package, NOT packaged by setuptools (src/ layout)
│   ├── normalization.py gips_ingestion.py gips_readiness.py standards.py
│   ├── master_data/     catalog, entities, ingestion, relationships
│   └── private_equity/  ilpa, ingestion, mapped_ingestion, portfolio, transaction_dictionary
├── src/ragwar_analytics/ ← installed package
│   ├── accounting/models.py   policies/models.py   performance/returns.py
│   └── portfolio/ reporting/ research/ risk/ screening/   (empty stubs)
└── tests/              flat; 56 tests + 24 subtests
```

Observation: there are **two code roots**. `performance_engine/` imports only work from the repo root, because `pyproject.toml` packages `src/` only. Placement is a decision for the owner (see §10).

### 9.2 Proposed target

```text
performance-analytics/
├── src/ragwar_analytics/
│   ├── kernel/            decimal.py  time.py  currency.py  ids.py  fingerprint.py
│   ├── ingestion/         base.py (adapter protocol, NormalizedBatch)  csv.py  excel.py
│   │   └── sources/       gips_report.py  ilpa_notice.py  custody_<vendor>.py
│   ├── accounting/        models.py  holdings.py  transactions.py  corporate_actions.py
│   ├── master_data/       entities.py  relationships.py  catalog.py
│   ├── policies/          identity.py  cash_flow.py  valuation_timing.py  fees.py
│   │                      return_method.py  composite.py  attribution.py  registry.py
│   ├── reconciliation/    breaks.py  holdings.py  cash.py  fees.py  gross_net.py
│   ├── performance/       subperiod.py  modified_dietz.py  twr.py  mwr.py
│   │                      linking.py  annualization.py  gross_net.py
│   ├── composites/        membership.py  weighting.py  dispersion.py
│   ├── benchmarks/        models.py  assignment.py  blended.py
│   ├── attribution/       contribution.py  brinson.py  linking.py (carino, menchero)  residual.py
│   ├── private_equity/    ← moved from performance_engine/private_equity
│   ├── risk/              ex_post.py  (phase-gated)
│   ├── evidence/          result.py  lineage.py  status.py  store.py (append-only)
│   ├── standards/         register.py  gips_readiness.py
│   ├── reporting/         package.py  disclosures.py  kpi_catalog.py
│   ├── integration/control_plane/  port.py (Protocol)  deny_all.py
│   └── research/ screening/        legacy compatibility only (frozen)
├── tests/
│   ├── unit/<module>/              contract + formula tests mirroring src
│   ├── golden/                     fixtures/*.json + README (derivation, tolerance, reviewer)
│   ├── property/                   hypothesis-based invariants (optional dev dependency)
│   ├── integration/                end-to-end synthetic pipeline, publication gate
│   └── conftest.py
├── examples/  data/  docs/  client_frontend/  manifests/  policies/   (unchanged roles)
└── performance_engine/             compatibility re-exports during migration, then removed
```

Migration approach: move one module per PR (for example `normalization.py` → `kernel/` + `ingestion/base.py`). Leave a re-export shim in `performance_engine/` so that every intermediate merge stays green, consistent with the PR review standard's ≤200-line target. Tests move with their module. The shim is removed only after nothing imports it.

---

## 10. Open decisions (owner input needed)

1. **Single code root.** Should `performance_engine/` be consolidated into `src/ragwar_analytics/` (recommended, for packaging and type checking), or stay separate as the PE/standards engine?
2. **Composite weighting default.** Beginning-of-period assets, or beginning assets plus weighted external flows? This changes composite returns and needs a documented policy before implementation.
3. **Gross treatment of custody/admin and bundled fees.** The GIPS provision must be verified against the current official source before any default is coded (AGENTS.md *Gross/net*).
4. **Attribution linking.** Carino or Menchero as the default multi-period method, and the residual tolerance per policy.
5. **Evidence persistence.** Use JSON files in the repo for P1, with DuckDB/PostgreSQL only when measured need justifies it (NFR-05).
6. **Dependency enforcement.** Approve `import-linter` (layers contract) and `hypothesis` as dev dependencies, and add `mypy src` to CI.

## Enforcement boundary (retained)

**No valid authorization means no protected data access, execution, or financial transaction.** Protected operations require deterministic authorization from the standalone Ragwar Control Plane. This repository must not implement a competing authority or an implicit bypass. There is no broker execution in Phase 1.
