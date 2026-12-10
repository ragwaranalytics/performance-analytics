# US Fund Explorer PoC 001

Research-only prototype on top of the existing dependency-free Ragwar Analytics client frontend. Built from \`feat/client-assurance-frontend\` without merging that branch or changing the financial calculation engine.

## Features
- Search a small, explicitly **synthetic** US ETF catalog by ticker, name, and category.
- Select funds to display simulated cumulative performance vs a simulated benchmark for 1M/3M/1Y/3Y/5Y.
- Display simulated sector/asset-class allocation donut, fund characteristics, peer median, and ranking.
- Click **Fetch fund news** to retrieve up to ten attributed Google News RSS headlines. Source links and publication timestamps are displayed; provider errors and empty feeds never generate fictional stories.
- Responsive layouts, accessible search/selection and SVG description, keyboard actions, reduced-motion-compatible interface.

## Local start

From repository root:

\`\`\`bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r fund_research_api/requirements.txt
uvicorn fund_research_api.main:app --reload --host 127.0.0.1 --port 8000
\`\`\`

Open http://127.0.0.1:8000/fund-explorer.html. The existing home page is at http://127.0.0.1:8000/.

For static-only preview, \`python -m http.server 8000 --directory client_frontend\` works, but on-demand news is unavailable because the \`/api\` endpoint is absent.

## Tests

\`\`\`bash
python -m pytest -q tests/test_fund_research_api.py
node --check client_frontend/fund-explorer.js
\`\`\`

## Source and security limitations

1. All returns, peer rankings, fund AUM, expense ratios and allocation percentages currently rendered by the explorer are illustrative synthetic values, not observed market data or financial recommendations.
2. Fund identities and titles are recognizable example funds; do not infer that synthetic characteristics reflect current prospectus disclosures.
3. The news route accepts only a server-side allowlist of tickers. It builds a controlled query, has fixed timeouts, limits returned results, rejects non-HTTPS Google News links, deduplicates and caches for fifteen minutes. It does not spider publisher pages, bypass paywalls, or persist article text.
4. News RSS access, availability, correctness and redistribution rights are external dependencies. Production requires provider and licensing review, rate limiting, source monitoring and identity/authorization controls as appropriate.
5. The API is read-only and serves local demonstration files. There are no portfolio account connections, user uploads, privileged Snowflake credentials, AI-generated investment advice or execution features.
6. No live SEC or Snowflake ingestion is included in this frontend increment. Production analytics require documented share-class selection, point-in-time universe membership, dividend and fee methodology, audited source lineage, independent numerical references and governance gates.
7. No deployment or production release is authorized by the PR. Preserve original marketing frontend and assurance-service disclaimers.

## Follow-up implementation contract

- Wire the \`/api/funds/search\`, \`/api/funds/{id}/performance\`, \`/api/funds/{id}/characteristics\`, \`/api/funds/{id}/holdings\` and universe ranking routes to approved SEC/Snowflake curated datasets.
- Replace mock performance and allocation records only after source reconciliation and independent metric validation.
- Distinguish total returns from market price returns, fund series from share classes, and mutual funds from ETFs.
- Add news provider licensing/quotas, request throttling, source trust and input/output evaluation artifacts.
- Require test results, accessibility review, human approval and applicable Ragwar Control Plane evidence before release.
