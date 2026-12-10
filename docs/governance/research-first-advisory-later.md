# Ragwar Fintech — Research First, Advisory Later

**Status:** Adopted strategic direction; implementation and legal review pending  
**Date:** 2026-11-08  
**Owner:** Ragwar Fintech  
**Scope:** Ragwar Ethical Investments and investment analytics products

## Decision
Build a research-first investment analytics platform. Do not offer individualized investment recommendations, discretionary portfolio management, or client-account trading until applicable legal, registration, operational, and supervisory requirements have been independently reviewed and satisfied.

**Research is not automatically exempt.** Under the Investment Advisers Act, advice about securities for compensation as a business may fall within investment-adviser regulation even when impersonal. The publisher exclusion is fact-specific; disclaimers do not create an exemption. Broker-dealer recommendations may trigger different obligations, including Regulation Best Interest.

## Product boundaries
1. **Research:** financial statements, valuation models, ethical screens, market commentary, benchmarks, reproducible backtests, and clearly labeled hypothetical portfolios. Subject to publication, conflicts, performance-presentation, and regulatory review.
2. **Governance:** deterministic classification and policy enforcement; human escalation for ambiguous or recommendation-like outputs; immutable evidence and approval records.
3. **Advisory (future, disabled):** client-specific asset allocation, security recommendations, account management, and trade execution. Enable only after documented legal authorization, licensing/registration where required, policies, supervision, and operational controls.

## Output risk classes
| Class | Example | Default disposition |
| --- | --- | --- |
| R1 | Company fundamentals and historical benchmark comparison | Research QA and disclosure review |
| R2 | Hypothetical $100,000 ethical portfolio or model allocations | Enhanced review for implied recommendations and performance claims |
| R3 | Security buy/sell signals or specific investment calls | Compliance review before distribution; not presumed exempt |
| A1 | Advice tailored to holdings, tax status, goals, risk tolerance | Block pending advisory authorization |
| A2 | Client-account trading or discretionary management | Block pending separate execution, custody, and regulatory authorization |

Classification is an engineering control, **not a legal conclusion**.

## Minimum requirements
- Record content type, audience, compensation context, data provenance, model version, assumptions, disclosures, and conflicts.
- Detect personalization and explicit or implied recommendations, including interactive AI dialogue and model portfolio suggestions.
- Fail closed for restricted advisory and execution features; never let an LLM override policy.
- Require documented human compliance decisions for borderline content.
- Preserve versioned research artifacts, reproducible calculations, approval identities, timestamps, and audit trails.
- Clearly separate hypothetical from live performance and disclose benchmark methodology, fees, assumptions, limitations, and survivorship/selection bias where relevant.
- No client-account credentials, trading permissions, or account-specific recommendations in the research-only product.
- Review subscription and publication cadence against the publisher exclusion with qualified securities counsel.

## Transition gates
**G0 — Research scope:** documented business model, target audience, compensation, product claims and legal review.  
**G1 — Research launch:** QA, ethical screening methodology, disclosures, conflicts, marketing review, monitoring, and evidence retention.  
**G2 — Advisory readiness:** counsel-led federal/state registration analysis, licensing/exams as applicable, fiduciary compliance program, client agreements, privacy/security, books and records, supervision, and vendor due diligence.  
**G3 — Advisory activation:** verified authorizations, human approval, client onboarding controls, suitability/best-interest analysis as applicable, account permissions, monitoring and incident procedures.  
**G4 — Trading activation (separate):** broker/custodian integration, authority validation, trade controls, reconciliation, and regulatory approval.

**Invariant:** No verified authorization → no governed advisory action or trade execution.

## Initial work backlog
1. Produce a legal issue checklist for publisher exclusion, investment adviser definition, state/federal registration, broker-dealer boundary, and marketing/performance rules.
2. Implement an output classifier and deterministic enforcement policy with negative tests.
3. Specify research publication QA and conflicts/disclosure templates.
4. Add hypothetical portfolio performance methodology and benchmark documentation.
5. Design audit/evidence schema and compliance approval workflow.
6. Create advisory readiness checklist without enabling advisory endpoints.

## References for counsel review
- Investment Advisers Act of 1940, sections 202(a)(11) and 206.
- *Lowe v. SEC*, 472 U.S. 181 (1985).
- SEC guidance on investment adviser status and fiduciary duties.
- SEC Regulation Best Interest (broker-dealer recommendations).
- SEC Investment Adviser Marketing Rule, where applicable.

*This is a product-governance decision record, not a legal opinion.*
