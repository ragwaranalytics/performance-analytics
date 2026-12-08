# Ragwar Analytics — Business and Product Intent

**Version:** 0.1 | **Date:** 2026-12-07 | **Status:** Draft for owner review  
**Scope:** Standalone financial analytics, performance measurement and assurance business  
**Positioning:** Financial Performance. Intelligent Analytics. Trusted Evidence.

## 1. Purpose

Ragwar Analytics intends to help investment organizations establish whether financial data, reported performance, investment models and analytical conclusions are accurate, reproducible, explainable and supported by evidence. The business combines institutional investment operations and performance measurement expertise with financial data engineering, deterministic analytics and governed AI.

The core proposition is not simply to produce a return figure, dashboard or AI narrative, but to establish a traceable basis for the result, identify material exceptions, and communicate defensible conclusions within an agreed engagement scope.

Ragwar Analytics is a distinct client-facing business and application from Ragwar Tech/Beacon. Shared engineering, evaluation and governance capabilities may be reused behind explicit interfaces. This separation does not establish a separate legal entity, registration or verifier qualification.

## 2. Target clients and outcomes

Asset managers, asset owners, institutional investors, investment consultants, private equity and other private-market managers, custodians, fund administrators, investment operations teams and finance functions.

Outcomes: reliable data and reconciled records; reproducible performance calculations; transparent return and risk drivers; defensible model validation; improved reporting controls; readiness for relevant standards; evidence-linked analytical reporting.

## 3. Service portfolio

| Service line | Intended scope | Client deliverables |
|---|---|---|
| Performance Verification Services | Independently reperform and reconcile investment or business performance against agreed criteria; TWR, MWR, IRR, multiples, fees, benchmarks, composites and private-market performance | Workpapers, reconciliation breaks, findings and limitations |
| Investment Model & Strategy Verification | Validate investment models, strategy assumptions, backtests, live versus hypothetical results, transaction costs, risk, constraints and data biases | Reproducibility assessment, stress tests, limitations and remediation |
| GIPS® Compliance Assistance | Readiness/gap assessment, policies, procedures, composite and pooled fund maintenance, reporting and disclosure support | Readiness report, action plan, supporting documentation |
| GIPS® Compliance Verification | Formal independent verification inquiries; performance examinations where appropriate; acceptance conditional on demonstrable capability, independence and applicable requirements | Scoped formal engagement only if eligible; otherwise assistance or independent verifier coordination/referral if available |
| AI-Assisted Data Validation & Engineering | Ingestion, ETL/ELT, classification, quality rules, reconciliation, anomaly detection and lineage; AI-generated tests and proposed validation rules | Pipelines, validated datasets, exception register, control evidence and quality reporting |
| AI-Assisted Analytics, Variance & Attribution | Investment and business analytics; actual/budget/forecast/prior-period variance, contribution, benchmark-relative allocation/selection, currency, factor and private-market drivers where suitable | Variance bridges, attribution workpapers, dashboards and reviewed evidence-linked commentary |
| Portfolio Alpha Measurement & Analysis | Active return, risk-adjusted alpha, beta, multifactor exposure, tracking error, information ratio, robustness and research/model verification | Risk-adjusted performance reports, model diagnostics, uncertainty estimates and findings |

Services are scoped by asset class, data availability, criteria, intended use, qualifications and acceptance. Broad performance reviews can extend beyond investments to business or model performance when suitable measurable criteria are agreed; they are not automatically formal assurance engagements.

## 4. Alpha, attribution and variance methodology intent

Distinguish three analytical questions:
- Variance: how actual results differ from a budget, forecast or historical comparison.
- Attribution: which exposures, holdings or decisions explain return or active return, under an explicitly selected model.
- Alpha: residual or excess performance relative to a specified risk model; not synonymous with active return.

Active return = portfolio return minus benchmark return, for matching periods and basis.

Single-period CAPM illustration: expected return = risk-free return + beta × (market return − risk-free return). Risk-adjusted excess = actual return minus that expectation. With portfolio 12.4%, market 10%, risk-free 4%, assumed beta 1.30, active return is 2.4 percentage points, implied return is 11.8% and risk-adjusted excess is 0.6 percentage points. This is not an estimated regression alpha.

Jensen alpha is the intercept in the time-series regression:
R_p,t − R_f,t = alpha + beta × (R_m,t − R_f,t) + error_t.
Multifactor models extend the specification with justified systematic factors, e.g. size, value, profitability, investment or momentum. Report sample size, observation frequency, benchmark selection, fee/currency basis, estimation assumptions, statistical uncertainty, model fit and annualization convention. Test rolling stability, alternative benchmarks and relevant residual diagnostics. Positive estimated alpha is not proof of skill, causality or future outperformance.

Research support includes DCF and relative valuation review, factor screening, research thesis comparison and backtest validation. Test out-of-sample results, look-ahead/survivorship bias, fees, turnover and execution costs. Taxes are considered where appropriate and data permits. Research ideas are hypotheses, not verified alpha or investment recommendations. Select methods appropriate to illiquid assets and irregular cash flows; do not mechanically apply public-market CAPM to private equity.

## 5. Financial data and calculation architecture

Source adapters (CSV, future Excel, databases and APIs)
→ immutable source evidence and ingestion metadata
→ normalized transaction, valuation, benchmark and reference data
→ data quality and reconciliation gates
→ deterministic calculation services (performance, risk/alpha, attribution, variance and model validation)
→ AI-assisted interpretation and proposed controls
→ evaluation, exception review, approval and reporting.

Keep source ingestion independent from calculation methodologies. Maintain versioned definitions, reproducible workpapers, source/result/implementation fingerprints, data lineage, independent reference calculations and explicit exception handling.

Private equity is an initial workload: ILPA granular/gross-up fund-level performance and portfolio-level gross performance remain separate domains; synthetic net ratio/spread methods require aligned fund and portfolio metrics. Future metrics include PIC, DPI, RVPI, commitments and unfunded capital. The existing research engine remains under independent-validation hold; formal definitions, sample comparisons and unresolved workbook discrepancies are not interchangeable with approved methodology.

## 6. AI and governance

AI may propose data rules, generate tests, assist exception investigation, summarize validated calculations and draft analytical commentary. AI is not the source of truth for financial numbers or independent verification opinions. Numerical outputs use explicit reproducible methods; consequential claims require evidence and competent human review. Clearly distinguish observed facts, assumptions, estimates and interpretations.

The intended governance model incorporates Ragwar Evals and the Ragwar Control Plane: evaluation criteria, authorization, audit artifacts, human approvals and release gates. Live enforcement is a future integration, not an existing capability of the public website.

No public-site financial uploads, credentials, client holdings or confidential inputs. Future secure portal requires access control, client isolation, approved data exchange, retention policies, encryption, audit logs and security review before use.

## 7. Commercial model (proposed)

| Offering | Revenue approach |
|---|---|
| Performance and model verification; alpha review | Fixed-scope or project-based professional services |
| GIPS assistance | Project fee or recurring readiness/maintenance retainer |
| Formal GIPS verification | Conditional, independence-preserving scoped engagement; no current verifier status claimed |
| Data engineering | Implementation and support fees |
| Data quality and reconciliation monitoring | Recurring managed services |
| Variance, attribution, risk and alpha reporting | Recurring analytics engagement |
| Future secure analytics application | Subscription or enterprise licensing after product readiness |

Pricing, terms, service levels, legal structure, independent verifier arrangements and launch criteria require explicit approval. Start with engagements that can be supported by demonstrated expertise and verified delivery capability rather than selling unimplemented platform features.

## 8. Client-facing application intent

The public application introduces each service, methodology, intended deliverables and engagement boundaries; lets prospective clients select a service and prepare a non-confidential engagement brief; opens an email draft for the client to review and send. Provide responsive accessible HTML, search-indexable content and dedicated service detail pages where useful. The separate public identity must not be merged into Beacon.

Future authenticated client workspace: engagement intake, approved data transfer, ingestion status, data exceptions, performance and risk dashboards, variance/attribution reports, model evidence, reviewer workflow, approved deliverables and export. Public marketing and secure processing remain separate.

## 9. Engagement and release boundaries

GIPS compliance assistance is not formal GIPS verification. Formal verification is organization-wide and independent; specific composite or pooled fund performance examinations are distinct. Determine competence, independence (including prior consulting work), applicable standards, engagement acceptance and authorized conclusions before offering formal verification. No current qualified verifier status, CFA Institute endorsement or completed GIPS opinion is asserted. Review current official GIPS standards for firms, asset owners and verifiers before acceptance: https://www.gipsstandards.org/.

No promise of alpha, investment outcomes, regulatory compliance or certification. No investment advisory service or investment recommendations are implied. Review relevant jurisdictional, legal, professional, trademark and commercial obligations before launch.

## 10. Delivery roadmap and current state

1. Service positioning and standalone public website — draft PR #5, seven service offerings including alpha detail page and local inquiry workflow.
2. Private equity ingestion/calculation research — separate draft PR #4, fund/portfolio calculations and validation evidence; independent financial approval outstanding.
3. Formal methodology and independent reference validation, including unresolved ILPA discrepancies and approved golden results.
4. Build capital metrics, benchmark/risk/alpha, variance and attribution calculation services with regression fixtures, uncertainty handling and reconciliation controls.
5. Introduce persistent data architecture and secure client workflows; verify data protection and operational controls.
6. Integrate evaluated AI commentary and Control Plane enforcement; demonstrate approved release and reporting gates.
7. Pilot scoped consulting engagements, validate repeatable delivery, then evaluate managed services and subscription readiness.

Current client front end is static; no live calculation, client data handling, AI backend or formal verification delivery is connected. Alpha is described as a service, not an implemented backend engine. Browser/accessibility checks, public launch review and business approval remain outstanding.

## 11. Success measures

Track independently verified calculation agreement, reconciliation coverage and unresolved exceptions, reproducibility of results, data lineage coverage, review turnaround, evidence-grounded narrative quality, client acceptance of deliverables, recurring engagement retention and realized commercial margin. Set numeric targets after baseline measurement and owner approval.

## 12. Review record

This draft consolidates the agreed separation of Ragwar Analytics, the proposed service lines and product direction. Commercial terms, roadmap order and technical implementation details are proposals rather than binding decisions. Revise with the owner as financial methodologies, professional capability, client requirements and engineering evidence mature.
