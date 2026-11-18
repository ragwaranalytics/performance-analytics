# Ragwar Performance Analytics — Requirements Baseline v2
**State:** proposed and reviewed specification; not a certification or implementation assertion.  
**Source:** prior Phase 1 requirements, existing `AGENTS.md`, and stakeholder-supplied enterprise analytics criteria (November 2026).

## Original Phase 1 requirements — retained with product boundaries
1. Point-in-time source dates and citations are required for external research and any research included in analytics reports.
2. Ethical screening remains independent from valuation, liquidity and risk and belongs to `ragwarfintech/research`; legacy research/screening stubs in this repository are compatibility-only pending review.
3. Performance claims identify calculation method, benchmark, currency, period, annualization and gross/net fee basis.
4. Protected operations deny by default and must be authorized through the external Control Plane; AI output conveys no authority.
5. No trading, brokerage access or personalized investment advice is in scope.
6. Begin with synthetic datasets and independently derived offline test cases before using external or protected financial data.

## Functional requirements
- **FR-01 Canonical ledger:** immutable, schema-versioned holdings, valuations, portfolio transactions, cash flows, fee events, benchmarks, corporate actions and portfolio/composite relationships. Use finite `Decimal`, timezone-aware dates, explicit currencies and source provenance.
- **FR-02 Ingestion:** initial CSV/Excel fixture adapters, then documented portfolio accounting and custody system connectors. Validate schema versions, dates, effective timestamps, idempotency keys, duplicate/revised/out-of-order events, quality metrics, lineage and source retention.
- **FR-03 Reconciliation:** independently reconcile holdings, trades, cash, corporate actions, fees and valuations. Expose residuals, tolerances, reasons, remediation and owner; block official release for unresolved material breaks.
- **FR-04 Returns:** separately test true valuation-based TWR versus cash-flow approximations, Modified Dietz, XIRR/MWR, linking, annualization, large-flow revaluations and gross/net fee policy including NAV-embedded, accrued and bundled fees. Document benchmarks, periods, and fee conventions.
- **FR-05 Composites:** maintain effective-dated membership, weighting, firm policy, inception/termination dates, dispersion and benchmark roles. Never treat composite return as unweighted average by default.
- **FR-06 Attribution and contribution:** distinguish absolute return contribution from benchmark-relative attribution; document Brinson variants, linking, cash/FX, benchmark assignments, interaction and explicit tie-out residuals.
- **FR-07 Risk:** phase-gated ex-post volatility, tracking error, downside and drawdown analytics. Label any modeled/ex-ante risks and independently validate factor-based expansions.
- **FR-08 Evidence/reporting:** produce reproducible report packages with inputs, dataset hashes, code and methodology versions, calculation results, material exceptions, approvals and disclosure references. Publication requires an independently authorized action.
- **FR-09 Semantic layer/UX:** version KPI definitions and a glossary; support accessible self-service portfolio, benchmark and composite drill-down views, scoped exports, aggregation, pagination and chart rendering separate from the calculation engine.
- **FR-10 AI assistance:** use entitled, versioned, source-grounded retrieval for explanations and exception investigation; distinguish draft commentary from official financial facts; AI may not change numbers, approve its own work or trade.
- **FR-11 Operational runbooks:** defined alerting and tested recovery procedures for ingestion failures, stale data, reconciliation breaks, pipeline reruns and report withholding.

## Nonfunctional requirements
- **NFR-01 Security:** least privilege, RBAC/ABAC when appropriate, tenant isolation, transport and at-rest encryption, secret management, audit trails, separation of duties and fail-closed protected operations.
- **NFR-02 Regulatory applicability:** separately trace mandatory GIPS obligations (where relevant), official guidance, SEC Marketing Rule applicability and institutional disclosure policies. GDPR, SOC 2, HIPAA, PCI DSS apply only where independently scoped; no automatic blanket compliance claims.
- **NFR-03 Data quality:** completeness, correctness, consistency, freshness, lineage, idempotency, provenance and reproducible correction history.
- **NFR-04 Performance:** define and benchmark workload-specific target ingest latency, reconciliation turnaround, query latency, dashboard responsiveness, concurrency and cost. No arbitrary universal limit of 5k–20k browser data points.
- **NFR-05 Scalability:** modular architecture first; document measured need before SaaS/PaaS distribution, streaming, microservices or horizontal scale.
- **NFR-06 Governance:** business glossary, data dictionary/catalog, methodology registry, semantic KPI versioning, effective-dated policies, evidence retention, access control and reviewer decision history.
- **NFR-07 Reliability:** retry safety, checkpointing, backup/recovery and incident handling, stale data notices and operational monitoring, with measurable SLOs when warranted.
- **NFR-08 TCO:** inventory data licenses, integration/reconciliation labor, storage/compute, AI spend, training, security review and ongoing support.
- **NFR-09 Testing and assurance:** independent golden financial fixtures, boundary/negative tests, deterministic replay, data integrity tests and exact CI results. Human review required for high-risk methodological changes.
- **NFR-10 Maintainability:** typed contracts, bounded dependencies, small reviewable PRs, documented source and policy versions, secure dependency scanning, and clear rollback plans.

## Milestones and validation
**P0 — migration:** preserve original source repo, reconcile all tracked files and binary fixtures, record old/new Git history and passing test commands before cutover.  
**P1 — PoC:** synthetic portfolio/cash flow/fee data → independently reconciled gross/net returns, benchmarks and evidence, with denied unauthorized publication.  
**P2 — ETL/custody:** idempotent source adapters, operational reconciliation, exception handling and lineage.  
**P3 — analytics:** composites, contribution, attribution, risk metrics and disclosures with validated reference cases.  
**P4 — client operations:** read-only portal, regulated disclosures and controlled publication via standalone authorization service.  
**P5 — advanced intelligence:** factor/manager analytics and AI explanations after data quality and methodology reviews.

## Acceptance gates
No numerical algorithm is accepted without independent expected values, negative conditions and stated tolerance. No unresolved material reconciliation residual may be hidden. Published versions are immutable and corrected through new evidence/revisions. Do not infer the feature is implemented from this document. The Control Plane remains independent and no new SaaS functionality is required for the PoC.

## References and distinctions
Official GIPS requirements and interpretations: https://www.gipsstandards.org/ ; October 2026 attribution guide is nonbinding guidance, subject to applicability. Stakeholder architecture references: https://cei.ai/choosing-enterprise-analytics-platform/ ; https://www.deloitte.com/us/en/what-we-do/capabilities/applied-artificial-intelligence/articles/data-and-analytics-platform.html . General enterprise advice was adapted to institutional custody and portfolio accounting rather than adopted wholesale.
