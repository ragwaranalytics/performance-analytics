# Performance Assurance PoC 001

Run the January 2026 synthetic USD month-end close from the repository root with Python 3.12 or newer.

```sh
python -m pip install -e '.[dev]'
python -m ragwar_analytics.performance.assurance001 examples/assurance001/close.csv > close-evidence.json
```

The console reports 250 processed, 246 reconciled (98.4%), four portfolios with exceptions, and a held batch. Exit 1 is expected for this rehearsal. The JSON includes every portfolio, signed residuals, the reference values, method version, and SHA-256 fingerprints. Exit 2 rejects an invalid batch. Exit 0 means ready for human review. All outputs are local drafts.

## Method and reference worksheet

The bundled fixture is a fixed USD close. Each row represents one synthetic portfolio scaled by its numeric ID. Opening NAV is the December 31 close. January 15 NAV is measured immediately before that day's external contribution. Month-end NAV is January 31 after fees. One actual management fee and one transaction cost are recognized at the closing boundary and already reflected in NAV. Gross adds back the management fee only. Transaction costs remain in both bases. The benchmark is a hypothetical USD total-return index. Returns cover one month without annualization.

| P001 independent worksheet | Reference |
|---|---:|
| First interval, 1,000 opening to 1,100 pre-flow | 10.00% |
| Capital after 1,000 contribution | 2,100 USD |
| Second interval net, 21 gain divided by 2,100 | 1.00% |
| Second interval gross, (21 gain + 21 management fee) divided by 2,100 | 2.00% |
| Linked net, 1.10 × 1.01 − 1 | 11.10% |
| Linked gross, 1.10 × 1.02 − 1 | 12.20% |
| Benchmark, index level 100 to 108 | 8.00% |
| Net arithmetic active return | 3.10 percentage points |

Scaling the accounting amounts preserves these reference returns. The USD 2 transaction cost for P001 is informational because both NAV bases already include it. This fixture covers only these fee treatments and this valuation calendar. The worksheet is a separate arithmetic derivation. Independent human verification remains open.

## Rehearse the hold

Read P247, P248, P249 and P250 in the JSON. Their signed book-minus-custody discrepancies are −5, +10, −25 and +50 USD. Gross and net can agree with the worksheet while custody reconciliation still holds the batch. Tolerances are inclusive at USD 0.01 and 0.000001 in decimal return units (0.01 basis points). The operator investigates against the two source valuations. To rehearse a resolved case, copy the fixture and align those four custody closes with their book closes. Rerun the copy and compare fingerprints and decisions. Retain the original as evidence. Repeating the same data and code reproduces the same output. The fixture models a discrepancy and does not establish which ledger would be authoritative in a real close.

There is no publication operation in this PoC. External authorization, independent review and custody source verification are separate milestones.
