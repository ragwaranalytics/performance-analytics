# Private Equity Performance Analytics — Methodology and Reference Implementation

**Ragwar Tech / Ragwar Analytics | RAGWAR-PE-001 | v1.0 | 2026-12-04**

**Status:** Proposed reference methodology; owner review pending. Owner: Performance Analytics (proposed). Scope: Performance Engine, fund/LP reporting and investment performance assurance. Documentation is not proof of implemented runtime controls, regulatory compliance or GIPS compliance.

> Build with purpose. Verify with evidence. Govern with integrity.

## 1. Capital accounting and fund lifecycle

| Term | Definition and treatment |
| --- | --- |
| Committed capital | Contractual amount an LP agrees to make available under its limited partnership agreement (LPA). Not a cash flow or investment value. |
| Capital call / drawdown | GP request for funding investments, management fees, expenses or other authorized purposes. Record notice, due and actual settlement dates separately; use actual LP cash flows for net performance. |
| Paid-in capital (PIC) | Cumulative actual LP contributions, including amounts funding expenses and subsequent redraws of recallable capital under the gross-of-recallables convention. Not necessarily the amount invested in portfolio companies. |
| Unfunded commitment | Remaining contractual funding obligation. Roll forward using LPA-defined commitment reductions, recallable amounts, amendments and expirations; do not assume commitment minus PIC is always sufficient. |
| Distribution | Value transferred to LPs, whether cash or in kind. Distinguish return of capital, gains, income and recallable amounts; value in-kind distributions using the applicable valuation policy. |
| Recallable distribution | Distribution that may be called again under the LPA. In this reference, recognize the distribution when paid, increase remaining commitment if contractually permitted, and add to PIC only on actual redraw. Do not net away both flows silently. |
| Recycled capital | Proceeds retained/reinvested within the fund instead of paid out and recalled; not automatically an external LP cash flow. |
| NAV / residual value | Fair value of investments plus cash and other assets less borrowings, accrued expenses, carry liabilities where applicable and other liabilities. Use the reporting entity or LP-attributable NAV consistent with the cash-flow scope. |
| Vintage | Cohort year, using a disclosed convention (e.g., first investment, first drawdown or initial close). |
| J-curve | Common, not guaranteed, pattern of initially weak net performance due to fees and immature investments followed by potential recovery as value grows and exits occur. |
| Gross / net | Gross and net refer to specified fee, expense and carry treatments, not inherently deal versus fund. Net LP results use actual contributions, distributions and attributable net NAV. Document gross methodology. |
| Carry / hurdle | GP profit participation under the LPA waterfall. A 20% carry and 8% preferred return are illustrative, not universal; catch-up, clawback and waterfall structure matter. |
| Subscription facility | Fund borrowing that bridges capital calls. Principal movements are financing, not LP external flows. Delay can raise or lower annualized IRR depending on economics; interest and fees can reduce NAV and TVPI. Report actual and separately modeled unlevered/without-facility performance with explicit assumptions. |

## 2. Calculation contract

Use a single scope, as-of date T, reporting currency, valuation basis, cash-flow convention and fee treatment throughout. Contributions C and distributions D are nonnegative magnitudes; signed LP flows are -C and +D. Terminal NAV is a synthetic positive (or negative if applicable) valuation flow for IRR/PME, not a real distribution. Include it once. Gross-of-recallables is the selected convention; disclose any alternative separately.

| Metric | Equation | Interpretation |
| --- | --- | --- |
| DPI | sum(D) / sum(C) | Realized value distributed per unit contributed. |
| RVPI | NAV(T) / sum(C) | Residual value per unit contributed. |
| TVPI | (sum(D) + NAV(T)) / sum(C) = DPI + RVPI | Total value, not annualized. |
| MOIC | (realized investment proceeds + residual investment value) / invested capital | Typically deal-level gross investment multiple; may also be reported at fund level if basis is specified. Not interchangeable with net LP TVPI by default. |
| XIRR | sum[CF(i) / (1+r)^((date(i)-date(0))/365)] = 0 | Annualized money-weighted return; actual/365 fixed, irregular dates. |
| KS-PME | [sum(D(i) * I(T)/I(i)) + NAV(T)] / sum(C(i) * I(T)/I(i)) | Benchmark-equivalent wealth ratio; >1 indicates relative outperformance under the chosen benchmark. |
| Direct Alpha | a = XIRR(CF(i) * I(T)/I(i)); alpha = ln(1+a) | Benchmark-adjusted annual return. Report discrete a and continuously compounded alpha explicitly; not arithmetic fund IRR minus index return. |

I(i) is a positive total-return benchmark level matched to the flow date; I(T) is the valuation-date level. Record benchmark identity, currency, version, dividend treatment and calendar mapping. Do not silently forward-fill or switch from price to total-return index. PME is conditional on benchmark selection, not proof of risk-adjusted skill. A zero denominator is undefined, not zero performance. XIRR may have no root or multiple roots; do not publish a guessed result. Preserve precision until presentation.

## 3. Worked synthetic examples (USD millions)

Assume a single LP with a 100 commitment; all payments reduce commitment, and 4 of the 12 distributed is recallable and remains eligible at T. All dates below are exactly one year apart on ACT/365. Synthetic benchmark levels are not market observations.

| Date | Contribution | Distribution | Recallable subset | Terminal NAV | Index |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2021-01-01 | 20 | 0 | 0 | 0 | 100 |
| 2022-01-01 | 10 | 0 | 0 | 0 | 110 |
| 2023-01-01 | 0 | 12 | 4 | 0 | 121 |
| 2024-01-01 | 0 | 0 | 0 | 30 | 133.1 |

NAV bridge: investments at fair value 35 + cash 2 - facility principal 5 - other liabilities/accruals 2 = 30. PIC = 30; unfunded = 100 - 30 + 4 = 74. The recallable 4 is part of the distribution, not an additional distribution.

| Result | Calculation | Expected |
| --- | --- | ---: |
| DPI | 12 / 30 | 0.400000x |
| RVPI | 30 / 30 | 1.000000x |
| TVPI | 42 / 30 | 1.400000x |
| XIRR | dated flows [-20, -10, 12, 30] | 15.174057% |
| KS-PME | (13.2 + 30) / (26.62 + 12.10) | 1.115702x |
| Direct Alpha (discrete) | XIRR([-26.62, -12.10, 13.20, 30]) | 4.703688% |
| Direct Alpha (continuous) | ln(1 + 0.0470368824) | 4.596416% |

MOIC example: a deal cost 8, realized proceeds 5, remaining fair value 7: (5+7)/8 = 1.50x gross deal MOIC; do not compare directly with fund net TVPI.

Subscription-line example: investing 10 and receiving 12 after two years gives annual IRR sqrt(1.2)-1 = 9.5445% and 1.20x TVPI. If the LP instead pays 10 one year before exit and the facility costs 0.5 deducted from the distribution, the LP receives 11.5: IRR 15%, TVPI 1.15x. This simplified scenario isolates timing and cost; actual without-facility reconstruction requires draw/repayment schedules, dates and financing expenses.

Waterfall illustration: 10 contributed for one year, 15 available at exit, 8% simple preferred return and 20% carry on remaining profit, no catch-up or other fees. Return capital 10, preference 0.8, residual 4.2; GP carry 0.84 and LP residual 3.36. LP total 14.16, GP 0.84. Actual LPA governs; do not use this simplified formula for complex waterfalls.

## 4. Python reference implementation (standard library)

This intentionally conservative solver accepts one chronological sign change after same-day aggregation. Nonconventional flows are held for specialist root analysis rather than silently selecting a root. Values use float for demonstration; production ledger amounts should use fixed-point/decimal arithmetic and explicit tolerances.

```python
from collections import defaultdict
from datetime import date
from math import isfinite, log1p, fsum

def xirr(dates, flows):
    if len(dates) != len(flows) or not dates:
        raise ValueError("Invalid cash-flow shape")
    by_date = defaultdict(float)
    for d, v in zip(dates, flows):
        if not isinstance(d, date) or not isfinite(v):
            raise ValueError("Invalid date or cash flow")
        by_date[d] += v
    pairs = [(d, v) for d, v in sorted(by_date.items()) if v]
    if len(pairs) < 2 or pairs[0][1] >= 0 or pairs[-1][1] <= 0:
        raise ValueError("Missing conventional investor cash flows")
    changes = sum((a[1] > 0) != (b[1] > 0)
                  for a, b in zip(pairs, pairs[1:]))
    if changes != 1:
        raise ValueError("HOLD: nonconventional cash-flow signs")
    scale = fsum(abs(v) for _, v in pairs)
    t0 = pairs[0][0]
    def npv(r):
        return fsum(v / (1 + r)**((d-t0).days/365)
                    for d, v in pairs) / scale
    lo, hi = -0.999, 1.0
    while npv(hi) > 0 and hi < 1e6:
        hi = 2 * hi + 1
    if not (npv(lo) > 0 >= npv(hi)):
        raise ValueError("HOLD: root outside supported bracket")
    for _ in range(200):
        mid = (lo + hi) / 2
        value = npv(mid)
        if abs(value) < 1e-12:
            return mid
        if value > 0:
            lo = mid
        else:
            hi = mid
    raise ValueError("HOLD: XIRR did not converge")

def metrics(dates, calls, distributions, nav, index):
    n = len(dates)
    if not n or any(len(x) != n for x in (calls, distributions, index)):
        raise ValueError("Invalid input shape")
    if dates != sorted(dates) or len(set(dates)) != n:
        raise ValueError("Require ascending unique dates; aggregate first")
    if any(not isfinite(x) or x < 0 for x in calls + distributions):
        raise ValueError("Invalid contribution/distribution")
    if not isfinite(nav) or any(not isfinite(x) or x <= 0 for x in index):
        raise ValueError("Invalid NAV or benchmark")
    pic, dist = fsum(calls), fsum(distributions)
    if pic <= 0:
        raise ValueError("HOLD: no paid-in capital")
    f = [index[-1] / i for i in index]
    cf = [d-c for c,d in zip(calls, distributions)]
    adj = [v*k for v,k in zip(cf, f)]
    cf[-1] += nav
    adj[-1] += nav
    a = xirr(dates, adj)
    return dict(dpi=dist/pic, rvpi=nav/pic, tvpi=(dist+nav)/pic,
                irr=xirr(dates, cf),
                ks_pme=(fsum(d*k for d,k in zip(distributions,f))+nav)
                       / fsum(c*k for c,k in zip(calls,f)),
                direct_alpha_discrete=a, direct_alpha_continuous=log1p(a))

if __name__ == "__main__":
    dates = [date(y, 1, 1) for y in range(2021, 2025)]
    result = metrics(dates, [20,10,0,0], [0,0,12,0], 30,
                     [100,110,121,133.1])
    expected = dict(dpi=.4, rvpi=1., tvpi=1.4, irr=.151740570639,
                    ks_pme=1.115702479339,
                    direct_alpha_discrete=.047036882399,
                    direct_alpha_continuous=.045964158010)
    for key, value in expected.items():
        assert abs(result[key]-value) < 1e-8, (key, result[key])
    assert abs(result["tvpi"]-result["dpi"]-result["rvpi"]) < 1e-12
    for key, value in result.items():
        print(f"{key}: {value:.9f}")
```

## 5. Excel implementation

Enter the worked example in A2:F5 as real Excel dates and numbers; columns A=Date, B=Contribution, C=Distribution, D=Recallable, E=NAV, F=Index. Put terminal NAV only on the final row; all other NAV cells are zero. Formula cells in G:L, row 2, fill down to row 5:

| Column | Formula |
| --- | --- |
| G signed LP flow | =C2-B2+E2 |
| H benchmark factor | =$F$5/F2 |
| I FV contributions | =B2*H2 |
| J FV distributions | =C2*H2 |
| K adjusted flow | =(C2-B2)*H2+E2 |
| L cumulative commitment usage | =SUM($B$2:B2)-SUM($D$2:D2) |

| Metric | Excel formula |
| --- | --- |
| PIC | =SUM(B2:B5) |
| Unfunded (commitment 100) | =100-L5 |
| DPI | =SUM(C2:C5)/SUM(B2:B5) |
| RVPI | =E5/SUM(B2:B5) |
| TVPI | =(SUM(C2:C5)+E5)/SUM(B2:B5) |
| XIRR | =XIRR(G2:G5,A2:A5) |
| KS-PME | =(SUM(J2:J5)+E5)/SUM(I2:I5) |
| Direct Alpha discrete | =XIRR(K2:K5,A2:A5) |
| Direct Alpha continuous | =LN(1+XIRR(K2:K5,A2:A5)) |
| IRR residual check | =XNPV(XIRR(G2:G5,A2:A5),G2:G5,A2:A5) |

Use number formats for multiples and percentages; never convert errors to zero with IFERROR. Reconcile positive denominator, positive benchmark levels, recallable <= distribution, date range, NAV count and sign changes before allowing outputs. XIRR can converge to one of several roots depending on guess; match Python's conservative acceptance policy for release. These are worksheet formulas, not a delivered or executed XLSX workbook.

## 6. Performance assurance and release boundary

- Ingest immutable transaction IDs, fund/LP scope, economic and settlement dates, classifications, currency/FX source, recallability, source references and NAV as-of date. Reconcile capital activity and NAV to administrator/custodian records with authorized adjustments.
- Require methodology version, benchmark identifier and observation dates, fee/financing basis, input hash, implementation version, calculation timestamp, run/workload ID, reconciliation results, root residual and exception reason.
- Golden fixture above: require TVPI = DPI + RVPI within tolerance; independently check 7 expected outputs; no calls, missing index, duplicate transactions, future flows, inconsistent scope, unsupported sign patterns and unexplained NAV differences must yield explicit exceptions/HOLD rather than fabricated metrics.
- Proposed gate: validated inputs -> reconciled accounting -> deterministic calculation -> independent verification -> authorized publication. HOLD affected results if required evidence is missing; release only within approved scope. A passing fixture is not live governance-enforcement evidence.
- Keep original and restated results with reason, authorizer, timestamps and version. No silent overwrites. Rollback by reverting the methodology commit and retaining prior output/evidence; exceptions require documented approval and revalidation.
- Before production use: independent financial-methodology review, tested transaction mappings, multi-currency and valuation-calendar policy, complex XIRR root handling, facility reconstruction, applicable regulatory review, and control-plane integration with runtime evidence. Reassess after changes to the LPA, calculation policy or benchmark.

## 7. References (consulted 2026-12-04)

- ILPA, [Performance Template and supporting guidance](https://ilpa.org/industry-guidance/templates-standards-model-documents/ilpa-templates-hub/ilpa-performance-template/).
- Kaplan and Schoar (2005), *Private Equity Performance: Returns, Persistence, and Capital Flows*, Journal of Finance.
- Gredil, Griffiths and Stucke (2023), [Benchmarking private equity: The direct alpha method](https://www.sciencedirect.com/science/article/pii/S0929119923000093); [authors' methodology site](https://directalphamethod.info/).

**Review status:** Reference examples only; no production data, no live enforcement claim, no independent approval. Both repositories should retain identical methodology versions; any divergence requires explicit versioning and review.
