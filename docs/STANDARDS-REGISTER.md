# External standards and methodology register

Date: 2026-12-07. Status: draft reference inventory, not an approved compliance rulebook.

Primary authorities: https://ilpa.org/ (private markets reporting and practices); https://www.gipsstandards.org/ (performance presentation and verification). These are external references, not endorsements, affiliations or claims of compliance. Retain client-specific LPA provisions, policies, applicable laws and effective periods. Do not redistribute uploaded copyrighted materials in this public repository.

## Reference inventory

| ID | Reference | Version / status | Intended use |
|---|---|---|---|
| ILPA-PT | Performance Template Definitions, Granular Methodology, and Supplemental Guidance Methodology Comparison | v1.1; 2025 reference package | Fund and portfolio performance; methodology-specific cash flows; research validation |
| ILPA-RT-LEGACY | Reporting Template with Guidance and Reporting Template Guidance | v1.1, October 2016 | Legacy fees, expenses, incentive allocations and capital account reporting |
| ILPA-RT-NEXT | Updated Reporting Template | v2.0, January 2025 | Go-forward reporting for funds still in investment period in Q1 2026 or commencing operations from January 1, 2026; source mapping pending |
| ILPA-CCD-LEGACY | Capital Call and Distribution Notice Template | v1.2, September 2018 | Historical notice ingestion and reconciliation |
| ILPA-CCD-NEXT | Updated Capital Call and Distribution Template | v2.0, September 2025 | Go-forward adapter priority; first delivery Q1 2027; funds adopting Performance Template launched from Q1 2026, otherwise launched from Q1 2027 |
| GIPS-V-FIRM | Standards for Verifiers, plus applicable firm standards, handbook and guidance | Select applicable edition by engagement and period | Firm-wide verification and distinct performance examinations |
| GIPS-V-AO | Standards for Verifiers When Verifying Asset Owners | Effective January 1, 2026 per cover; uploaded cover retains public comment dates. Official verifier page currently links the same-titled 40-page document with the same cover wording; confirm authoritative edition and applicability before use | Asset owner-wide verification; separate examination scope |
| GIPS-V-FMP | Standards for Verifiers When Verifying Fiduciary Managers | Effective January 1, 2026 per cover; UK pension scheme assets within Part 6 of CMA Order | UK-specific fiduciary manager verification and examinations only |
| GIPS-INDEP | Verifier Independence guidance (including FMP-specific guidance) | Applicable edition to be confirmed | Acceptance, independence and prior-service assessment |

Official sources checked 2026-12-07:
- https://ilpa.org/industry-guidance/templates-standards-model-documents/ilpa-templates-hub/
- https://ilpa.org/industry-guidance/templates-standards-model-documents/ilpa-templates-hub/ilpa-reporting-template/
- https://ilpa.org/industry-guidance/templates-standards-model-documents/ilpa-templates-hub/ilpa-capital-call-distribution-template/
- https://www.gipsstandards.org/standards/gips-standards-for-verifiers/
- https://www.gipsstandards.org/standards/gips-standards-for-asset-owners/
- https://www.gipsstandards.org/standards/gips-standards-for-fiduciary-management-providers/

Uploaded file fingerprints (SHA-256, computed from supplied bytes):
- ILPA-Best-Practices-Capital-Call-and-Distribution-Notice-Template-v1.2.xlsx: 46a975a95131c1d4da7dd26e49fb2e3fafc048f17cec22543fa7b21dbc2dbc0b
- 2020_gips_standards_verifiers_when_verifying_fiduciary_managers.pdf: 5d1bfb53a4e9fe06e7a03094f9b5069333530d7fd30e504904c438f086d69f78
- 2020-gips-standards-verifier-when-verifying-asset-owners.pdf: 94ae090a90c70fc16b549be8bb2fb05cb50db8fb15ca25d6dc9b9eea5d0f8d45

## Proposed private markets assurance domains

1. Notice lifecycle: parse fund/LP identifiers, issue and due dates, local currency, current/prior/cumulative contributions/distributions, unfunded commitment and transaction breakdown. Workbook v1.2 sheets are Template and Trans. Type Definitions. Validate prior/current balances and notice totals; preserve distinctions among inside/outside commitment fees, recalls, return of excess capital, carry/clawback, tax withholding, cash and stock distributions. A notice due date is not proof of settlement or the performance effective date. Reconcile to actual bank/custodian records and accounting ledger. Prevent duplicate notices and parent/detail double counting. Preserve version and LPA-dependent treatment; explain breaks rather than assuming every cumulative balance must tie to different reporting definitions.
2. Capital account and fee reporting: validate NAV rollforward, commitments, fees/offsets, carried interest, expenses, related-party amounts and fund-of-funds reporting. Distinguish disclosure consistency from verification of contractual fee calculation; require actual LPA, fee schedules and underlying evidence.
3. Performance: feed validated economic transactions and NAVs into separate fund-level and investment-level engines with approved mapping, methodology, valuation and date conventions. Cross-reconcile reports without equating every reporting field with a performance cash flow.
4. Adapters: retain legacy v1.x schemas for historical records, prioritize review and mapping of v2.0 materials before production. Record source version, source hash, cell/record lineage, currency, effective period, mapping revision, reconciliation and approval. Missing evidence -> HOLD.

## Proposed GIPS assurance workflow

Separate organization profiles (firm, asset owner, applicable UK fiduciary manager), verification versus performance examination, and assistance versus formal independent engagements. No formal verification capability is currently established.

Based on the supplied verifier references (asset owner printed pp. 1–11; fiduciary manager printed pp. 1–10):
- Acceptance: qualified independent verifier, agreed scope and periods, applicable criteria, responsibilities and limitations.
- Planning: risk/materiality, control environment, reliable independent evidence and documented risk-based sampling across relevant population and periods.
- Testing: organization definition, completeness and non-duplication of assets, membership/classification, policies, outliers, input data, actual assets, recalculation, benchmarks and report/disclosure checks, error correction and applicable notification.
- Evidence: documented tests, samples and rationale, exceptions, findings, judgments, management representations and authorized reports.
- Boundaries: organization-wide verification is not a claim that an individual fund/composite return was verified; a performance examination is distinct. Verification does not assure operating effectiveness of compliance controls or every compliance requirement. Inquiry alone is insufficient where other procedures are reasonably available.
- Asset owner scope includes total funds, composites of total funds and additional composites, and oversight-body reporting. Fiduciary manager scope is restricted to the applicable UK pension scheme population; scheme-relative returns and FMP composite rules are distinct.

## Governance and next milestones

Proposed implementation: versioned source register -> applicability assessment -> approved requirements mapping -> test procedure and evidence schema -> independent validation -> Control Plane approval. Retain human judgment for sufficiency, materiality, independence, sampling and report issuance. AI may propose checks and draft explanations, never issue an independent verification opinion.

Next: obtain and review complete ILPA v2.0 packages; verify authoritative applicable GIPS editions, guidance and jurisdiction; establish a traceability matrix with rule IDs and page/provision references; then implement notice and reporting adapters, reconciliation and assurance tests. Do not treat this inventory as a complete clause-by-clause GIPS assessment or approved production implementation.
