# Ragwar Analytics

Investment research, ethical screening, portfolio analytics, and performance measurement.

## Scope
Phase 1 supports general investment research, education, analytics, and supervised decision support. **No brokerage connectivity, trade execution, personalized advisory recommendations, or protected account access** is implemented.

## Architecture
Domain capabilities remain separate from the Ragwar Control Plane. The standalone control plane is the authorization and enforcement authority for any protected operation. Domain services must never interpret an AI-generated instruction as operational authorization.

## Quick start
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
ruff check .
pytest -q
```

The initial portfolio return example is educational only; not a substitute for cash-flow-aware, benchmark-aware investment performance measurement.
