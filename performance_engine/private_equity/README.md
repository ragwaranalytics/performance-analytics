# Private equity performance engine — ILPA v1.1 draft

Status: research / independent review required. Not approved for reporting or production.

## Scope and source
Source: user-supplied ILPA-PT-Supplemental-Guidance-Methodology-Comparison-v1.1.xlsx.
SHA-256: c7a9135e426b4af44fe087ebeda7748c59f62d0141927f3561df12cbceb194db.
Reference date 2024-06-30, USD, cumulative fee-paying LP allocation, since inception.
The workbook itself is not committed; only sample transaction fixtures and expected results are transcribed.

The Granular Methodology excludes specified fees/expenses from gross calculations. The Gross Up Methodology includes aggregated calls and specified add-backs. Both produce gross/net with/without subscription facility impact. The engine calculates fund-to-investor IRR (Actual/365) and the template's fund-level multiples (net TVPI and gross fund-level multiple, described as MOIC/TVPI in the sample). Investment-level realized/unrealized returns are manual inputs in the workbook and not implemented.

## Usage
From repo root with Python 3.12+ (standard library only):

```python
from datetime import date
from decimal import Decimal
from performance_engine.private_equity.ilpa import CashFlow, calculate

report = calculate("granular", [
    CashFlow(date(2023, 6, 30), "Capital Call: Investments", Decimal("-100")),
    CashFlow(date(2024, 6, 30), "NAV", Decimal("120")),
], date(2024, 6, 30), "USD")
print(report)
```

Run: `python -m unittest discover -v`.

Transaction rules are explicit per reporting view. Negative calls and positive distributions are LP perspective; signed working-capital reclassifications, synthetic repayments and excess capital returns are supported. One closing NAV is mandatory. Currency is a single reporting currency, not a conversion function. Unknown descriptions fail closed; no broad substring matching. The implementation assumes classified, already-allocated amounts and does not independently verify the ledger, facility statements or fee timing.

## Reference and exceptions

| View | Granular cached IRR | Granular multiple | Gross-up cached IRR | Gross-up cached multiple |
|---|---:|---:|---:|---:|
| Gross with | 44.648269% | 1.428986 | 43.118098% | 1.391534 |
| Net with | 30.038086% | 1.283069 | 30.038086% | 1.283069 |
| Gross without | 22.443059% | 1.328889 | 22.273082% | 1.306418 |
| Net without | 16.250241% | 1.228690 | 16.240589% | 1.010352 |

References: Granular Methodology_Sample B8:H44, N10:Q11, T8:W9; Gross Up Methodology_Sample B8:H29, M9:P10, S8:V9. Cached values are not independently approved.

- EX-001: Gross Up Methodology_Sample M9 uses E10:E83/B10:B83, omitting the +300 management-fee add-back in row 9. Including all classified flows produces two detected XIRR candidates (~44.79465% and ~328373.75%). No single IRR is published; view HOLD. Reviewer must determine whether row 9 should be included or re-dated, not arbitrarily choose a root.
- EX-002: Gross Up Methodology_Sample V8 uses "Gross up Outstanding Fund-level Subscription Facility", whereas row 28 and comparison table B53 use "Gross Up Outstanding Balance from Fund-level Subscription Facility". Its cached numerator 48,800 omits 10,500. Including the balance gives 59,300/48,300 = 1.2277432712. Treat this as a proposed correction, not authoritative approval.
- EX-003: Granular v. Gross Up Method B6/J6/L6 includes subscription-facility fees/interest in net without, while granular sample rows 12/33 and denominator W9 exclude them. Draft follows sample for these entries, pending methodology decision.
- EX-004: Comparison table B11/G11/I11/K11/M11 includes deemed GP contributions in gross views, while sample denominator T9/V9 excludes them; draft follows sample formula (-D-D). No sample deemed contribution exists to validate.
- EX-005: Methodology Comparison G38/H38 template inclusion formulas omit accrued facility interest adjustments, yet Granular Methodology_Sample row 41 and comparison table B21 include them. Draft follows the sample and comparison table for that adjustment.

## Assurance
Separate canonical input/result SHA-256 and source-file implementation SHA-256; input order is normalized. Tests cover fixture values, known discrepancies, fee exclusion, break-even, input permutation and invalid categories/NAV. Numeric XIRR searches a finite log-rate grid and can miss tangential/out-of-range roots; it is a diagnostic, not a proof of uniqueness. Amounts use Decimal but the IRR solver uses floats. No universal guarantee of reproducibility across Python/platform versions is asserted. Reference hashes are not yet approved or pinned. Release status is always HOLD_PENDING_INDEPENDENT_VALIDATION, regardless of computational success.

Before production: resolve methodology exceptions; establish independent human-approved references; add sign/category and reconciliation controls, currency/rounding policy, facility balance and NAV substantiation, and broader scenarios including multi-root/no-root cases; pin verified golden results; integrate actual Control Plane gate and human authorization. No live Control Plane enforcement, custody reconciliation, fund-accounting ingestion, commitment/DPI/RVPI reporting or asset-level returns is claimed. Do not infer those from this module.

The original Performance Assurance PoC 001 remains separate; this branch does not merge or modify its PRs.

## CSV ingestion and batch calculation

```bash
python -m performance_engine.private_equity.ingestion \
  --input examples/private_equity/transactions.csv \
  --as-of 2024-06-30 \
  --output /tmp/pe-evidence.json
python -m unittest discover -v
```

On Windows, substitute an unused writable path for /tmp/pe-evidence.json. The output parent directory must exist. The CLI never overwrites existing files. Keep financial source files and evidence in approved storage, not public Git repositories.

### Data contract

A UTF-8 CSV (optional BOM) contains one reporting date, supplied explicitly on the command line, and since-inception transactions in LP perspective. Required columns (order immaterial):

| Column | Meaning |
|---|---|
| fund_id | Stable fund identifier |
| allocation_id | Investor or reporting allocation identifier; use an explicit aggregate allocation ID for a fund-level dataset |
| methodology | granular or gross_up |
| currency | Single three-letter reporting currency per group; no FX conversion |
| transaction_id | Stable unique ID within fund/allocation/methodology |
| effective_date | ISO YYYY-MM-DD, no later than as-of |
| description | Exact ILPA category from the chosen methodology, case-insensitive |
| amount | Signed plain decimal, up to 18 integer and 6 fractional digits |

Every group must contain exactly one nonnegative closing NAV at the reporting date. Closing facility balances and quarter-end adjustments must also use that date. Calls normally use negative amounts; distributions normally use positive amounts. Signed reclassifications are permitted; upstream accounting sign/classification approval remains required. The input is already allocated and classified, not a raw custodian ledger. Do not combine different investors, report dates, or currencies into one calculation. Alternate methodologies represent alternate views, not additive exposures.

### Processing and evidence

1. Hash the original file bytes, parse CSV, normalize identifiers/currency/methodology/labels and amounts.
2. Validate all rows, check duplicate transaction IDs, group currencies and closing NAV counts. Reject the entire batch on any input validation failure; never calculate on a partial ledger.
3. Group by fund, allocation and methodology; invoke the existing ILPA calculator for all four views.
4. Write one JSON artifact containing input and normalized hashes, pipeline implementation hash, row counts, group results, original CSV line/transaction ID lineage, calculation fingerprints and error details. Results are sorted deterministically; source hash and lineage reflect original row ordering.
5. Preserve release HOLD. A successfully calculated batch is not an approval.

Exit codes: 0 = CALCULATED_UNVERIFIED; 1 = I/O, argument/runtime failure or size-limit failure (argparse syntax errors use 2); 2 = REJECTED input; 3 = HOLD due to calculation ambiguity/failure. A HOLD batch may retain calculated groups as diagnostic evidence only. The JSON schema identifies the precise outcome. File limits: 20 MiB and 100,000 records; no production throughput guarantee. Archive the exact source alongside evidence under appropriate access controls. JSON writing is exclusive-create, not a crash-atomic transaction.

The synthetic example has ten rows across three calculation groups. Regression tests additionally ingest both existing ILPA reference fixtures and compare with direct calculator outputs, including the documented gross-up IRR HOLD. No Excel adapter, database persistence, source reconciliation, FX conversion, scheduler, cross-batch duplicate registry or live Control Plane connection is claimed. Those are separate integration milestones.

## Granular definitions v1.1 — formal reference and portfolio domain

Source: ILPA Performance Template Definitions – Granular Methodology v1.1, released January 2025. Source PDF SHA-256 d47d9de1a405ecd88d09ef3c4214d9aff8c507ad9e57da11eac72386da142ee9. Page references below use the printed page numbers, excluding cover. The PDF itself is not redistributed.

- Printed pp. 1–4: explicit granular fund transaction parent/subcategory mapping in transaction_dictionary.py. CSV ingestion v2 retains source and normalized description and dictionary version. Parent and detailed records are alternative levels of reporting; submit only non-overlapping economic records. No automatic parent/detail overlap or ledger reconciliation is claimed.
- Printed p. 2: paid facility fees/interest are included only in levered returns. This supports the granular sample's treatment in EX-003, not the contradictory comparison table.
- Printed pp. 4, 7–8: accrued facility fees/interest are added back for gross with and gross/net without; this supports the sample treatment in EX-005. The formal label is accepted as an alias.
- Printed p. 3: deemed GP contribution is defined, but the specific workbook inclusion discrepancy EX-004 is not conclusively resolved by this definition. Retain existing draft rule.
- EX-001 and EX-002 concern the gross-up workbook and remain open; this granular source is not a gross-up methodology approval.
- Printed pp. 7–8: fund-level net IRR/TVPI and gross IRR/MOIC are based on aggregated fee-paying investor flows/NAV, with lender transactions for the unlevered calculation. Existing allocation-level reports remain diagnostic unless an upstream fee-paying aggregate allocation is supplied. A fund IRR is not an average of individual investor IRRs.
- Printed pp. 5–6, 9: portfolio-level returns use fund-to-investment flows and quarter-end fair market value, excluding other fund assets/liabilities. Non-cash dividends, PIK and undistributed unrealized stock are represented in FMV, not added to cash proceeds or invested capital.
- Printed p. 10: ratio and spread methods synthesize total portfolio net IRR and net MOIC. The source uses fund-level gross TVPI terminology in the net MOIC paragraph; for granular, gross fund-level MOIC is defined on p. 8. Selection of matching source metrics and facility basis requires approval.

### Investment CSV contract

Run from repository root:
```bash
python -m performance_engine.private_equity.portfolio_ingestion \
  --input examples/private_equity/investments.csv \
  --as-of 2024-06-30 \
  --output /tmp/pe-portfolio-evidence.json
python -m unittest discover -v
```

Fields: fund_id, investment_id, cohort, currency, transaction_id, effective_date, description, amount. Use fund-perspective signed amounts (negative invested capital, nonnegative proceeds/valuation), one closing Fair Market Value per investment, including explicit zero for fully realized investments. Supply since-inception data and an explicit reporting-date cohort of realized or unrealized. Draft convention: partial exits remain in the unrealized cohort until the investment is fully realized. A realized cohort must have zero closing FMV. This convention and amount-sign restrictions are implementation decisions, not asserted to be universal ILPA requirements. Currency must be consistent within a fund. Portfolio and investor datasets must not be mixed or summed. Whole-batch rejection precedes calculations; results are grouped by fund and report realized/unrealized/total IRR and MOIC using aggregated flows, not averaged returns. Empty cohorts are NOT_APPLICABLE. Ambiguous or absent IRR is HOLD. Evidence retains source bytes hash, normalized hash, pipeline and calculation hashes and row lineage. Store real financial data in approved private storage only.

### Synthetic net performance

```python
from decimal import Decimal
from performance_engine.private_equity.portfolio import synthetic_net

# Decimal fractions for rates; unitless multiples for MOIC.
synthetic_net(Decimal("0.12"), Decimal("0.10"), Decimal("0.08"), "ratio")
# 0.096 = 9.6%
synthetic_net(Decimal("0.12"), Decimal("0.10"), Decimal("0.08"), "spread")
# 0.10 = 10%
```

For ratio, portfolio gross × fund net / fund gross; for spread, portfolio gross − (fund gross − fund net). Zero denominator is HOLD. Negative fund metrics in ratio calculations retain diagnostic value but HOLD for review. No near-zero numerical threshold has been approved. The caller must select matching total-portfolio and aggregate fund metrics for the same date, currency, facility basis and metric kind; automatic joining of fund and portfolio evidence is not implemented. These functions do not apply synthetic net figures to realized/unrealized extracts. All outputs remain unapproved.

### Outstanding milestones

Independent human validation of the reference cases and cohort methodology, resolution of gross-up discrepancies, verified golden hashes, paid-in/commitment/DPI/RVPI metrics, reconciliation and overlap controls, persistent storage, approved fund-to-portfolio evidence linkage, reporting template generation and live Control Plane enforcement remain open. This is a research implementation, not ILPA certification.
