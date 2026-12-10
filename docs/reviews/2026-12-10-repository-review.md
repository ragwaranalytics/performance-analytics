# Repository review — 2026-12-10

Scope: whole repository at `786e356` (`main`). This review only reports findings. It changes no code.
Nothing here is a GIPS-compliance assessment.

## Commands run (Python 3.13, ruff 0.16.9, mypy 2.3.1, pytest 9.1.1)

| Command | Result |
|---|---|
| `python -m pytest -q` (no install) | 2 collection errors: `ragwar_analytics` not importable |
| `PYTHONPATH=src python -m pytest -q` | 56 passed, 24 subtests passed |
| `python -m unittest discover` | 43 run, 2 errors (same import failure) |
| `ruff check .` | 34 errors (19 I001, 7 F401, others) |
| `ruff format --check .` | 27 files would be reformatted |
| `mypy src performance_engine` (not in CI) | 39 errors in 9 files |

GitHub Actions on `main`: **Python quality** and **Private equity CI** both fail at `786e356` and `6a42ecb`. The last green run was at `32dae88`.

## Findings (most severe first)

### 1. `main` CI is red. High.
- `private-equity-ci.yml` runs `python -m unittest discover` without installing the package. `tests/test_returns.py` and `tests/test_accounting_policy_contracts.py` import `ragwar_analytics`, which lives under `src/`, so both tests fail to import.
- `python-quality.yml` installs `ruff>=0.9` with no upper bound. The current ruff turns on more rules by default, so `ruff check .` now fails with 34 errors. Pin ruff, or set an explicit `[tool.ruff.lint] select`.
- `pyproject.toml` sets `packages.find where = ["src"]`, so `performance_engine` is never packaged. It only imports because the repo root is on `sys.path`.

### 2. Running `ruff --fix` would break portfolio ingestion. High, if someone applies it.
`performance_engine/private_equity/ingestion.py:20` imports `MAX_ROWS` but never uses it (F401). `portfolio_ingestion.py:13` re-imports `MAX_ROWS` (and `AMOUNT`, `CURRENCY`, `IDENTIFIER`) from `.ingestion`. If autofix removes that import, the next import of `portfolio_ingestion` fails with an `ImportError`. Import these names from `performance_engine.normalization` directly.

### 3. `FeeTreatmentPolicy` accepts gross/net definitions that contradict AGENTS.md. Medium.
`src/ragwar_analytics/policies/models.py` only checks that `gross_deducted <= net_deducted`. It accepts all of the following:
- gross that deducts `MANAGEMENT` or `PERFORMANCE` fees, which makes gross identical to net;
- net that deducts no manager fees (`frozenset()` for both sets);
- `BUNDLED` with no decomposition rule.
This goes against "Missing or ambiguous fee treatment fails closed". The manager-fee hierarchy is also mixed into the same flat `FeeCategory` enum as custody, tax and fund-expense categories, while AGENTS.md asks for a separate hierarchy.

### 4. `FeeEvent` accepts contradictory flags. Medium.
`included_in_nav=True` together with `paid_externally=True` is accepted. A fee that is both embedded in NAV and paid outside the portfolio is the double-count case that AGENTS test #2 asks to rule out. Reject that combination, or document what it means.

### 5. `PolicyIdentity` accepts a `datetime`. Low.
`isinstance(x, date)` is true for `datetime`, so the constructor passes. `applies_on(date)` then raises `TypeError: '<=' not supported between datetime and date`. Use `type(x) is date`.

### 6. `simple_return` uses `float` and accepts any ending value. Low.
`src/ragwar_analytics/performance/returns.py` goes against the rule to use `Decimal` for financial calculations. It also returns `-1.5` for `(100, -50)` without a domain check. The module is labelled educational, but it is the only return function in `src/`.

### 7. `CashFlow` accepts a zero amount. Low.
`amount=Decimal("0")` passes validation. A zero external flow is usually a data error, so reject it or flag it explicitly.

### 8. ILPA output depends on the caller's Decimal context. Low.
`ilpa.calculate()` computes multiples under the caller's ambient context. `ingest()` wraps it with `prec = 40`, but a direct call uses the default 28. `portfolio.calculate_portfolio` sets its own `localcontext`, so `calculate` should do the same to keep reruns deterministic (AGENTS test #9).

### 9. Provenance hash covers only one file. Low.
`portfolio.calculate_portfolio` records `implementation_sha256` of `portfolio.py` only, but it calls `xirr_roots` in `ilpa.py`. A change to the XIRR solver would not change the recorded implementation fingerprint.

### 10. Portfolio ingestion duplicates the shared normalizer. Low (maintainability).
`portfolio_ingestion.py` re-implements CSV framing, size/row limits and width checks rather than using `normalization.normalize_csv`, as `ingestion.py` and `gips_ingestion.py` do. Its duplicate key `(fund_id, investment_id, transaction_id)` also allows the same `transaction_id` under two investments in one fund.

### 11. Type checking is not in CI. Low.
`mypy` is a dev dependency, but no workflow runs it. It reports 39 errors: 17 in `portfolio_ingestion.py`, 11 in `ingestion.py`, plus a protocol mismatch in `mapped_ingestion.py:73`, where `CsvRecordAdapter.fields` is declared settable but the adapter gives a read-only attribute.

## Gaps against the AGENTS.md build order
Items 2–5 of the build order (gross/net TWR, gross-to-net reconciliation, composites, Brinson attribution) are not implemented yet. `src/` contains only contracts and `simple_return`. This is consistent with `plan.md`. It is listed here so that no one reads the docs as proof of implementation.

## Suggested order of fixes
1. Make CI green: install the package in the unittest workflow, pin or configure ruff, decide how `performance_engine` is packaged. Then fix the `MAX_ROWS` import before anyone runs `ruff --fix`.
2. Tighten the fee contracts (findings 3, 4), with a negative test for each case.
3. Address the determinism and provenance fixes (findings 8, 9), then add mypy to CI.
