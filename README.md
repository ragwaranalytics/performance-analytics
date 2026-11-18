# Ragwar Performance Analytics

Deterministic institutional investment performance measurement, portfolio and benchmark analytics, custody/portfolio accounting reconciliation, composites and governance-ready reporting.

> **Status:** early-stage prototype. The presence of requirements, formulas or tests does not establish GIPS compliance, production certification, independent verification, personalized advice or trading capability.

## Documentation
- [Master implementation plan](plan.md)
- [Reviewed functional and nonfunctional requirements](docs/requirements.md)
- [Engineering and financial methodology guardrails](AGENTS.md)
- [Architecture](docs/architecture.md)

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
ruff check .
pytest -q
```
These commands are proposed validation steps; they have **not been executed** for this migration.

## Provenance and migration
Source repository: `ragwarfintech/analytics`, pinned main snapshot `428099c514e03a59db3f10d9f76d973061dac269`. The files here are being copied on a migration review branch, **not** a full original commit graph. The baseline Excel workbook was transferred with identical source/destination Git blob hash `7ceae8d40da99f9bef687116476647888b3fd515`. Do not declare cutover complete until a history-preserving Git migration is reviewed and tests/reconciliation pass. The original repo remains unchanged.

## Boundary
Ragwar Analytics owns portfolio accounting/performance and analytics. BMS and Ethical Investments remain in `ragwarfintech`. Existing `research` and `screening` Python package placeholders copied with the source snapshot are not a mandate to move the Ethical Investments platform here. The external Ragwar Control Plane independently governs protected access and publication; LLM output is never authorization.
