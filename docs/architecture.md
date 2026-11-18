# Architecture baseline

- `research`: source-grounded, dated research artifacts and provenance.
- `screening`: customizable ethical eligibility policies, **separate** from financial merits.
- `performance`: performance measurement with explicit methodology and cash flow handling.
- `portfolio`: holdings and portfolio analytics.
- `risk`: concentration and volatility analytics.
- `reporting`: presentation and source-backed outputs.

## Enforcement boundary

**No valid authorization means no protected data access, execution, or financial transaction.**

Protected operations require deterministic authorization from the standalone Ragwar Control Plane. This repository must not implement a competing authority or an implicit bypass. No broker execution in Phase 1.
