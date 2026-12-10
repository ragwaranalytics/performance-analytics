# Architecture — Ragwar Performance Analytics

**Status:** version 0.3 — owner-accepted target design (2026-12-10). Amendments and ADRs accepted by the owner on 2026-12-10; independent document review and merge checks remain pending. This is a design baseline, not release authorization. It does **not** claim that any component is implemented, GIPS-compliant or independently validated. Component inventory is inherited from v0.2 against repository commit `786e356`; **[exists]**, **[partial]** and **[proposed]** are not independent live-code attestations.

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
    RPT -- authorized release only --> USERS
    RF -. no calculation dependency .- RA
```

Boundary rules:

| Boundary | Rule | Source |
|---|---|---|
| Analytics ↔ Control Plane | Analytics application services call the external authorization port before protected access and again before publication. The adapter may be absent for isolated synthetic tests only; any protected operation fails closed. Deny by default. No calculation logic moves into the Control Plane, and no authorization logic moves into calculations. | AGENTS.md *Mission*; requirements §Original 4 |
| Analytics ↔ ragwarfintech | BMS and Ethical Investments research stay in `ragwarfintech`. `research/` and `screening/` here are legacy compatibility stubs only. | AGENTS.md *Phased delivery*; README |
| Engine ↔ AI | AI reads verified `CalculationResult`s and drafts text. It never writes numbers, evidence or approvals. | Invariant 5 |
| Engine ↔ semantic layer / UI | Dashboards and KPI definitions sit downstream and are read-only. They never modify authoritative results. | FR-09 |

---

## 2. Layered pipeline and dependency direction

Arrows represent **runtime data flow**, not Python imports. Domain modules depend inward on contracts and kernel primitives; application services orchestrate them. Ingestion adapters construct canonical records (not the reverse); policies depend on kernel/canonical contracts; calculation modules depend on canonical inputs and policy contracts, not storage, UI, network or Control Plane clients. Reporting consumes validated evidence projections. Infrastructure implements application ports. Enforce explicit forbidden imports rather than treating runtime flow as a linear import hierarchy.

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
    L7["L7 result reconciliation — gross↔net, attribution↔active return,<br/>tolerance check, release eligibility"]
    L8["L8 application release service / reporting / AI (read-only results)"]
    CP{{"Control Plane port (mandatory for protected operations)"}}

    L0 --> L1 --> L3
    L2 --> L3
    L2 --> L4
    L3 --> L4
    L4 --> L5
    L4 --> L6
    L5 --> L6
    L4 & L5 & L6 --> L7
    L7 --> L8
    L8 -- publication request --> CP
    EV[("evidence store — CalculationResult,<br/>lineage, fingerprints")]:::xcut
    L4 & L5 & L6 & L7 --> EV
    EV --> L8

    classDef xcut fill:#eef,stroke:#669,stroke-dasharray:4 3;
```

Notes:

- **Policies (L2) depend only on the canonical model** (for enums such as `FeeCategory`). They describe treatment and perform no arithmetic. This matches the current `policies/models.py` docstring.
- **Accounting events (L1) describe what happened. Policies (L2) decide return treatment** (Invariant 3). A `FeeEvent` is never implicitly a `CashFlow`.
- **Reconciliation appears twice.** L3 checks accounting completeness *before* calculation. L7 ties results out *after* calculation. A plausible return does not substitute for L3.
- **Enforcement (proposed):** adopt `import-linter` contracts for forbidden edges, with explicit exceptions for composition roots and adapters. A separate application layer owns orchestration. PE and risk are optional branches with their own applicability and prerequisites; portfolio-only results do not require attribution or composites when outside the requested scope.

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
| `evidence/` | `CalculationResult`, input and policy fingerprints, lineage graph, immutable result content and append-only lifecycle events (see §5) | Be overwritten; a correction is a new revision | **[proposed]** |
| `standards/` | Reference register, applicability screening, GIPS readiness assessment (always HOLD) | Emit a compliance or verification claim | **[partial]** `performance_engine/standards.py`, `gips_readiness.py` |
| `reporting/` | Report packages, disclosures, exports, semantic KPI definitions | Recalculate or adjust numbers | **[proposed]** stub package |
| `application/` | Orchestrate run, verification, release eligibility and authorization requests; resolve ports | Calculate returns or grant authority | **[proposed]** |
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
    participant App as Application service
    participant CP as Control Plane (external)
    participant Ing as Ingestion
    participant Rec as Reconciliation
    participant Perf as Deterministic engine
    participant Ev as Evidence store
    participant Rev as Independent verifier
    participant Rep as Reporting
    Op->>App: request run (scope, input snapshot, policy versions)
    opt Protected data or operation
        App->>CP: authorize scoped access
        CP-->>App: decision or failure
        break Absent, invalid or denied authorization
            App-->>Op: denied; no protected access
        end
    end
    App->>Ing: normalize and validate batch
    break Invalid batch or unresolved duplicate conflict
        Ing-->>App: reject atomically
        App->>Ev: record rejection evidence
        App-->>Op: rejected; no official calculation
    end
    Ing-->>App: canonical events and lineage
    App->>Rec: input tie-out with resolved policy snapshot
    break Material or unresolved blocking input break
        Rec-->>App: HOLD
        App->>Ev: record break and HOLD
        App-->>Op: withheld
    end
    App->>Perf: validated inputs and policies
    Perf-->>App: scoped calculated results
    App->>Rec: reconcile results
    App->>Ev: append immutable results and checks
    break Failed or missing mandatory reconciliation
        App->>Ev: record HOLD
        App-->>Op: withheld
    end
    App->>Rev: independent verification against reference evidence
    Rev-->>App: scoped verification verdict
    break Failed or missing required verification
        App->>Ev: record HOLD
        App-->>Op: withheld
    end
    App->>Rep: prepare exact report artifact and hash
    Rep-->>App: package fingerprint
    App->>CP: authorize release of exact package and evidence
    alt Valid scoped authorization and all local gates pass
        CP-->>App: verifiable authorization
        App->>Rep: release exact authorized package
        App->>Ev: record release receipt
    else Denied, expired, unverifiable or unavailable
        App->>Ev: record blocked release attempt
        App-->>Op: withheld; no bypass
    end
```

### 5.1 Evidence and lifecycle

- Separate calculation state (`REJECTED`, `HOLD`, `CALCULATED`, `RECONCILED`, `VERIFIED`) from release-attempt state (`BLOCKED`, `AUTHORIZED`, `RELEASED`). These are proposed names to map to the existing Control Plane vocabulary, not replacements for it. Missing evidence never counts as PASS. HOLD cannot become release-eligible by authorization alone.
- A correction is a new immutable revision referencing the previous result. Record invalidation/supersession and restrict downstream use of obsolete results; never edit a published package. Revocation blocks subsequent protected operations; retain the historical receipt and follow incident procedures for already distributed reports.
- Canonical calculation identity includes normalized input and source hashes, tenant/subject scope, as-of and period, policy content digests and versions, calculation method/version, source revision, code/build and dependency fingerprint, Decimal precision/rounding, currency/FX/calendar conventions and schema version. Serialize deterministically with stable keys and ordering. Exclude run timestamps, mutable status and approvals from the calculation content digest; store them separately. Identical canonical inputs and execution contract must reproduce the same canonical result bytes and digest; execution across supported runtimes is a tested claim, not assumed.
- Authorize protected reads before access. Release requires a verified Control Plane decision bound to workload, actor, action, subject/tenant, environment, exact package and evidence digest, applicable code/policy identity, validity period and unique decision/operation ID. Validate authenticity, scope, expiry, replay and revocation through the agreed Control Plane contract. Recheck authorization and eligibility at execution; publish atomically/idempotently with a receipt. No alternate export, API, dashboard or AI route bypasses the gate. A missing integration is a denial for protected operations.
- Operational authorization is not financial verification. Independent verification must establish correctness before requesting publication; Control Plane authorization cannot cure a failed reconciliation or a missing policy. Synthetic local checks use only non-protected fixtures and are labeled non-official.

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
| I8 | Missing or ambiguous fee treatment fails closed | `FeeTreatmentPolicy` must classify every observed category | Unknown category → failure; unresolved bundle → HOLD unless explicit approved whole-bundle/identified-portion treatment or supported estimation is applicable |
| I9 | Protected publication requires external authorization | `integration/control_plane/` deny-by-default | No authorizer configured → publish denied; forged decision → denied |
| I10 | Composite ≠ unweighted mean of portfolio returns | `composites/` requires an explicit weighting policy | Unequal returns with unequal assets: 100 at 10% and 300 at 2% gives 4%, not 6% |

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
    P["Property-based tests<br/>linking within stated precision, Brinson effect sum,<br/>zero-fee gross == net, canonical permutation invariance"] --> N
    N["Negative / fail-closed tests<br/>missing, duplicate, conflicting, late, unauthorized"] --> E
    E["End-to-end synthetic pipeline<br/>ingest → reconcile → returns → attribution → evidence → publish denied"] --> D
    D["Determinism / replay<br/>identical fingerprints across reruns and Python 3.12 / 3.13"]
```

Rules: expected values are never copied from the implementation output. Fixtures record who derived them, how, and at what tolerance. Pure, golden and synthetic tests make no live-market or network calls; separately scoped integration/security tests may exercise authorized isolated services. CI runs `ruff check .` and `python -m pytest -q` on 3.12 and 3.13 (`.github/workflows/python-quality.yml`). Mypy is not in CI yet; adding it is proposed.

### 8.2 Required behavioral tests (AGENTS.md §Tests) → planned location

| AGENTS # | Behavior | Planned test module | Status |
|---|---|---|---|
| 1 | No fees ⇒ gross == net; manager fees reduce net only; transaction costs per policy | `tests/performance/test_gross_net.py` | net ⊇ gross contract exists; calculation pending |
| 2 | Accrued → paid deducted once; externally paid; NAV-embedded, no double count | `tests/performance/test_fee_treatment.py` | reversal-reference contract exists |
| 3 | Bundled fee treatment requires approved policy and evidence; unclassified fee ⇒ failure | `tests/policies/test_fee_policy.py` | pending |
| 4 | Flow on start/end boundary; same-day aggregation; large flow without required valuation ⇒ fail | `tests/performance/test_cash_flow_timing.py` | large-flow threshold validation exists |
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
│   │                      fx.py  calendar.py  tolerances.py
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
│   ├── application/       run.py  verify.py  release.py  ports.py
│   ├── integration/control_plane/  port.py (Protocol)  deny_all.py
│   ├── ai/                phase-gated, read-only drafts
│   └── research/ screening/        legacy compatibility only (frozen)
├── tests/
│   ├── unit/<module>/              contract + formula tests mirroring src
│   ├── golden/                     fixtures/*.json + README (derivation, tolerance, reviewer)
│   ├── property/                   hypothesis-based invariants (proposed dev dependency)
│   ├── integration/                end-to-end synthetic pipeline, publication gate
│   └── conftest.py
├── examples/  data/  docs/  client_frontend/  manifests/  policies/   (unchanged roles)
└── performance_engine/             compatibility re-exports during migration, then removed
```

Migration approach: move one module per PR (for example `normalization.py` → `kernel/` + `ingestion/base.py`). Leave a re-export shim in `performance_engine/` so that every intermediate merge stays green, consistent with the PR review standard's ≤200-line target. Tests move with their module. The shim is removed only after nothing imports it.

---

## 10. Owner-accepted adoption decisions (2026-12-10)

| ADR | Accepted design decision | Conditions |
|---|---|---|
| ADR-01 | One installable `src/ragwar_analytics/` package; migrate `performance_engine/` in small PRs | Temporary packaged compatibility imports or documented breaking change; wheel installed in clean environment outside checkout; all PE and standards tests included; remove shims only after consumers migrate |
| ADR-02 | Beginning-of-period asset weighting for initial composite **TWR** policy | Explicit strategy, membership, common currency and valuation period; weighted external flows and aggregate TWR as later alternative policies; composite MWR uses aggregated cash flows and values, never weighted IRRs |
| ADR-03 | Explicit fee policy per composite/fund and reporting basis | Transaction costs reduce gross and net; management fees reduce net; custody/admin treatment explicitly configured and disclosed; no silent defaults on unknown categories or ambiguous fees; approved bundle fallback as below |
| ADR-04 | Brinson–Fachler first; Cariño as initial multi-period linking method | Document arithmetic active-return target, equal-return limits, log-domain failures, per-period tie-out and residual limits; Menchero is an alternative only after independent comparison |
| ADR-05 | Versioned JSON evidence store for synthetic P1, behind a persistence port | Runtime artifacts outside tracked source; atomic append/create-only, access controls, manifest hashes, replay, retention/backup and recovery; no client data in Git; production immutability requires stronger storage controls |
| ADR-06 | Add `import-linter`, `hypothesis`, and `mypy` CI as mandatory dev checks | Separate dependency PR, pinned compatible versions and security review; clean lint baseline, all suites collected, test wheel install, no hard-coded PASS |

### 10.1 Standards interpretation and Ragwar policy

Official source checked 2026-12-10: [CFA Institute GIPS Standards Handbook for Firms](https://www.gipsstandards.org/standards/gips-standards-for-firms/gips-standards-handbook-for-firms/), provisions 2.A.13–16, 2.A.36–39, 2.A.40–42; [Calculation Methodology Q9](https://www.gipsstandards.org/qadatabase/calculation-methodology-question-9/). Scope: firms, not a universal policy for every reporting regime. Confirm applicability, subsequent guidance and actual contractual fee terms before approving a client policy.

- Initial gross basis excludes separately identified management, custody and administrative fees when a valid adjustment is supported; deduct transaction costs. Net includes transaction costs and applicable investment management fees (including carried interest where applicable). A policy may retain additional costs, documented consistently and disclosed. Underlying fund expenses and pooled fund treatment require specific policy review (2.A.38 and relevant guidance). Never add back or deduct an event twice.
- If actual transaction costs are unavailable, supported estimates may be permissible under the applicable provisions and policy. If a bundle cannot be decomposed or appropriately estimated, the standards provide a conservative deduction approach under 2.A.14 (whole bundle or identified portion meeting the applicable basis). Implement only after explicit policy approval; otherwise HOLD. Document any difference between the stricter Ragwar intake rules and external standards. Update AGENTS.md/requirements if inconsistent rather than silently overriding them.
- Use fund/strategy-specific valuation rules: private-market quarterly TWR valuation rules differ from liquid strategies' large-flow requirements. MWR applicability, annualization, leverage/subscription lines, underlying fund expenses, and fee estimates require their own approved policies. No generic rule for every asset class. A software test pass is not GIPS compliance or independent GIPS verification.
- For synthetic testing, propose Decimal context precision 34, ROUND_HALF_EVEN, no presentation rounding inside calculation; exact checks for identities where arithmetic is exact, numerical residual tolerance of 0.00000001 absolute decimal return units (0.0001 bp) for initial attribution fixtures only. Version numerical precision, source-rounding allowances and operational materiality independently. Client/ledger tolerances require explicit approval by currency, magnitude and source precision; no universal amount threshold. Unexplained material breaks block release; numerical tolerance never silently waives missing data or permits reallocation of residual.

---

## 11. Financial correctness and independent assurance (mandatory)

### 11.1 Reference model and numerical boundaries

An independently derived manual spreadsheet or reference implementation is required for each supported calculation method, not just a second implementation sharing the same helper code. Keep fixture inputs, expected values, formulas, assumptions, source precision, version and reviewer evidence in a golden fixture manifest. Use the manual reconciliation workbook as a parallel calculation oracle: imported source values → independent formulas → system outputs → variance → disposition. Never populate expected results from system output. Require full-population controls and risk-based samples with reproducible selection, including failures. For synthetic fixtures the expected values below are exact unless stated otherwise.

| Case | Independent expected value | Edge or failure companion |
|---|---|---|
| No flows, 100 → 110 | 10% | zero capital, missing valuation, mixed currency |
| Midperiod contribution 50; opening 100, pre-flow 110, post-flow 160, close 176 | TWR = 1.10 × 1.10 − 1 = 21%; Modified Dietz = (176−100−50)/(100+0.5×50) = 20.8% | wrong valuation side, absent required valuation, same-day flow ordering |
| Composite: opening 100 at 10%, 300 at 2% | (10+6)/400 = 4% | equal-weight 6% must fail; missing member, zero denominator, mismatched basis |
| PE: paid-in 100, distributed 40, remaining NAV 80 | DPI 0.4; RVPI 0.8; TVPI 1.2 | zero paid-in, recallable distribution, unsettled notice, unsupported currency |
| One-year dated cash flows −100, +110, 365 days | MWR 10% (ACT/365) | no root, multiple roots, no terminal NAV, duplicated terminal cash flow |
| Brinson–Fachler §8.3 | 30 bp + 20 bp + 20 bp = 70 bp active return | missing benchmark sector, mismatched benchmark basis, residual above tolerance |
| Fees: beginning 100, ending 108 after embedded management fee 2; no flow, no other fees | Gross 10%, net 8% under stated simple period policy | fee paid after accrual must not deduct again; reversal, bundle, externally paid fee |

For timing-sensitive fees, XIRR/MWR, FX, corporate actions, multi-period attribution and PE calculations, use methodology-specific reference fixtures. Test contributions/withdrawals on boundaries, late revisions, leap years, business calendars, stale prices, FX direction and missing rates, signed flows, gross/net basis mismatch, extreme magnitudes, precision drift, and nonpositive capital. A return at or below −100% must be handled explicitly by method; Cariño requires portfolio and benchmark period returns greater than −100%. Handle equal/near-equal active returns with analytic limit and stable numerics; never substitute a different method silently. A missing sector record differs from an explicitly validated zero weight; support out-of-benchmark holdings only with explicit policy. MWR solver must report convergence, residual and ambiguity; no default to arbitrary root. Composite membership and FX conversion require point-in-time snapshots; no look-ahead or survivorship substitution. PE cash flow settlement and recallable distribution treatment must be policy-driven; compute fund and investment perspectives separately.

### 11.2 Two-agent review and deterministic gates

- Implementing agent writes code and tests, but cannot attest to its own independent review. A distinct review agent receives the exact commit, requirements, changed files, risk tier and reference fixtures; it inspects behavior, edge cases, failure paths and attempts to falsify invariants. Prefer independent oracle derivation; model diversity where available is helpful but not proof of independence. Missing review evidence is a gate failure, not a rubber stamp.
- Reviewer records exact commit/tree, test commands, scope, findings by severity, independent expected-value derivations, unresolved gaps and verdict. Critical/high financial, security or authorization findings block merge. Medium issues need explicit disposition; exceptions cannot bypass mandatory financial/security invariants. Changed code or policy invalidates stale evidence. Human owners approve methodology, risk exceptions where permitted and consequential releases at required boundaries; they do not replace automated tests.
- CI verifies lint, type checking, import contracts, complete test discovery across both existing suites, installable wheel tests outside the repo root, golden and property tests, negative tests, coverage of risk-critical branches, replay and authorization denial. Fault-injection tests cover missing, corrupted and stale evidence, interrupted writes, expired/forged decisions and retry/replay. Never infer quality from a pass count alone.
- Risk scope at intake: low = documentation/non-functional; moderate = bounded internal synthetic changes; high = calculation, financial policy, reconciliation, data/schema or authorization changes; critical = client financial publication or protected production operation. Map to the existing Control Plane manifest/risk policy before enabling enforcement; no competing local authorizer. Require independent financial verification and applicable human approval for high/critical work. Deterministic checks are mandatory at every applicable tier.

---

## 12. Adoption and delivery sequence

These are proposed work packages, not replacements for the existing roadmap. Reconcile milestone IDs and acceptance criteria with plan.md, AGENTS.md, requirements.md and ROADMAP.md before merging this document.

| Order | Work package | Exit evidence |
|---|---|---|
| 0 | Architecture-only PR | owner accepts ADRs, independent review resolves findings; verify all Mermaid renders; traceability and standards references checked |
| 1 | Packaging and CI hygiene | lint baseline resolved; all test suites collected; clean wheel install outside checkout; type checks; no behavior change |
| 2 | Shared kernel, canonical contracts, immutable evidence and synthetic intake | deterministic serialization and policy resolution; idempotency/revision tests; baseline PE tests still pass |
| 3 | Input reconciliation and initial portfolio returns | independent spreadsheet and negative tests for subperiod TWR, Modified Dietz and gross/net; material breaks HOLD; explicit method applicability |
| 4 | PE metrics and MWR, result reconciliation | golden settlement/capital/IRR cases, explicit residuals, deterministic replay and error cases |
| 5 | Composite/benchmark/attribution and risk modules | point-in-time membership, independent weighted returns, Brinson and Cariño tie-out, scope-specific risk fixtures |
| 6 | Reporting and external publication authorization | scoped authorization, denial/revocation/replay tests; verified evidence + exact report package hash; protected release blocked until approved |
| 7 | AI assistance (phase 5 in original roadmap; confirm mapping) | retrieval restricted to current verified, authorized results; drafts with numeric provenance; prompt-injection and unauthorized access tests; no authoritative write capability |

### 12.1 Review disposition

**OWNER ACCEPTED — conditional architecture pass.** Owner acceptance recorded on 2026-12-10; independent document review, traceability and merge checks remain required. No production, external publication or compliance approval follows from this disposition. Reported baseline (56 tests and 24 subtests, mypy clean, 34 pre-existing Ruff errors, no mypy CI) was provided with v0.2; not independently rerun in this document review. Existing module status and source commit are inherited from v0.2; live branch state, all source documents and rendered revised diagrams must be verified in the architecture PR. The original five diagrams were reported rendered; the amended Mermaid diagrams are not yet render-tested. The owner accepted the proposed ADRs, synthetic numerical settings, sequencing and risk-scoping approach on 2026-12-10, subject to their stated implementation conditions. Client-specific policies and tolerances still require applicable approval. No executable code is changed by this architecture-only update.

## Enforcement boundary (retained)

**No valid authorization means no protected data access, execution, or financial transaction.** Protected operations require deterministic authorization from the standalone Ragwar Control Plane. This repository must not implement a competing authority or an implicit bypass. There is no broker execution in Phase 1.
