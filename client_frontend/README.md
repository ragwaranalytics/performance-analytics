# Ragwar Analytics — standalone client front end

Separate from Beacon and the private equity engine PR. Static, dependency-free HTML/CSS/JavaScript, no financial system integration. The page is a service offering and inquiry preview, not a secure client portal or live verifier dashboard.

## Preview
From repository root:
```bash
python -m http.server 8000 --directory client_frontend
```
Open http://localhost:8000. The page can later be deployed independently to a static hosting service with client_frontend as its publish directory. No deployment is performed by this PR.

Seven distinct service lines: general performance verification, investment model/strategy validation, GIPS compliance assistance, formal GIPS verification inquiries, AI-assisted data validation and engineering, AI-assisted analytics, variance and attribution, and portfolio alpha measurement and analysis. Formal verification is conditional on demonstrated capability, independence and acceptance; no current qualified-verifier status, partner arrangement, CFA Institute endorsement or completed assurance is claimed. General reviews and readiness consulting are not GIPS verification. Confirm business capability, engagement terms, trademark wording and independence process before publishing. References: https://www.gipsstandards.org/standards/gips-standards-for-verifiers/ and https://www.gipsstandards.org/standards/gips-standards-for-firms/.

Contact uses the publicly listed Ragwar Tech email as a provisional shared contact; replace it with an approved Ragwar Analytics business address before deployment if desired. No data submission API, analytics tracking, accounts, upload or persistent storage. The form builds a non-confidential brief locally and opens the user's mail application only on explicit click. Confidential records must use a separately agreed secure channel. The emblem is a provisional CSS/SVG brand mark, not a supplied corporate logo.

## Review checks
Check mobile at 320 CSS px, 200% zoom, keyboard navigation and focus, form validation, copy fallback, email draft, no-JS email fallback, link routing, contrast and screen reader announcements. Manual browser/accessibility testing and legal/commercial review remain release gates. Do not treat this PR as a production release.

AI-generated validation rules, tests, exception summaries and narratives are proposed consulting deliverables. Calculations remain governed by explicit methodology; human review is required. No AI model or analytics calculation is connected to this static front end.

Portfolio alpha: alpha.html is a separate static detail page. The illustrative CAPM arithmetic uses assumed beta, not fitted regression. Actual Jensen alpha regression, factor models, tracking error, information ratio, confidence intervals, rolling diagnostics and research verification are proposed backend/consulting capabilities only. The inquiry selector includes the alpha service. Verify detail-page navigation and inquiry selection before release.

Investment performance variance replaces FP&A variance in the analytics service. performance-variance.html describes external flows, large-flow valuation and linked TWR, distinct significant-flow policies and a synthetic example. No live cash flow engine or automated GIPS determination is connected to the public website.
