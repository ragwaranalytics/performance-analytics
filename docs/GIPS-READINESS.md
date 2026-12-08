# GIPS firm compliance assistance — initial traceability milestone

Source: CFA Institute, GIPS Standards Handbook for Firms, November 2020, explanation of provisions in Sections 1–8, supplied 566-page PDF. SHA-256 6984e2f6502b211f51ab5b458ed51772dd840a8b92f93050305f9e63e7071001. Official reference: https://www.gipsstandards.org/. The document is not redistributed. Confirm subsequent guidance, interpretations, Q&As, laws and effective dates before real use.

## Distinct workflows

Report ingestion normalizes assertions in submitted reports; compliance assistance tracks applicability, policies, evidence and remediation across the defined firm; independent verification requires a qualified independent verifier and separate engagement. No tool claims compliance or issues an opinion.

## Phase sequence (proposed M5.1 subdivisions)

| Milestone | Handbook scope | Acceptance evidence |
|---|---|---|
| M5.1a | Initial selected provisions 1.A.1–9, 1.A.20, 2.A.24, 2.A.41; report routing | Workpaper prompts linked to provision IDs, evidence identifiers, gap states, no automatic approvals; regression tests |
| M5.1b | Section 1 | Complete applicable requirements/recommendations inventory, firm scope, policies, monitoring, distribution, corrections, notification and claims review |
| M5.1c | Section 2 | Approved valuation, flow, fee, TWR/MWR, benchmark and input methodology rules; independent recalculation tests |
| M5.1d | Section 3 | Composite and pooled fund definitions, membership histories, classifications and eligibility reconciliation |
| M5.1e | Sections 4–7 | Distinct report-type and return-method requirements; numerical/disclosure completeness, conditional applicability and independent comparison |
| M5.1f | Section 8 | Applicable advertising and disclosure review, distribution and version evidence |
| M5.1g | Cross-section readiness | Human-reviewed applicability, authenticated supporting evidence, remediation and documented limitations |
| M5.2 | Separate verifier standards | Engagement qualification and independence, sampling, workpapers and authorized reporting; no formal opinion from software |

Sections 4–7 are routed by composite/pooled fund and TWR/MWR, not by layout. Eligibility to present MWR needs separate assessment (1.A.35). For traditional composite portfolio TWR, 2.A.24 (printed p.100) covers monthly frequency, large-flow subperiods if not daily, daily-weighted other flows, policy and linking. Private market composite portfolio TWR follows 2.A.41 (printed p.128), including quarterly frequency and daily-weighted external flows. These are distinct from private equity MWR methods. Existing GIPS CSV observations are not underlying financial transactions.

## Initial workpaper interface

```python
from datetime import date
from performance_engine.gips_readiness import assess_readiness, Review

assessment = assess_readiness("SYNTHETIC-FIRM", date(2025, 1, 1), date(2025, 12, 31), [
    Review("FIRM-005", "gap", (), "reviewer-1", "Guidance monitoring process missing"),
])
```

States: NOT_ASSESSED, EVIDENCE_REVIEW_REQUIRED, GAP_RECORDED, APPLICABILITY_REVIEW_REQUIRED. Evidence identifiers are supplied SHA-256 strings, not authenticated source objects. Non-applicability requires evidence and rationale and remains subject to review. Firm-wide baseline prompts cannot be excluded in this prototype. Even if every prompt has evidence, the overall state is READINESS_REVIEW_REQUIRED and release HOLD. The catalog is not exhaustive and no automated substantive provision tests are implemented in this increment. Report routing is standalone, not integrated with ingestion yet.

Evidence security, artifact retrieval, client isolation, applicability approval, provision-level automated tests, report reconciliation, reviewer authorization and Control Plane integration remain outstanding. Do not use real client evidence in public Git repositories. Run python -m unittest discover -v.
