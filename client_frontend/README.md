# Ragwar Analytics — standalone client front end

Separate from Beacon and the private equity engine PR. Static, dependency-free HTML/CSS/JavaScript, no financial system integration. The page is a service offering and inquiry preview, not a secure client portal or live verifier dashboard.

## Preview
From repository root:
```bash
python -m http.server 8000 --directory client_frontend
```
Open http://localhost:8000. The page can later be deployed independently to a static hosting service with client_frontend as its publish directory. No deployment is performed by this PR.

Four distinct service lines: general performance verification, investment model/strategy validation, GIPS compliance assistance, and formal GIPS verification inquiries. Formal verification is conditional on demonstrated capability, independence and acceptance; no current qualified-verifier status, partner arrangement, CFA Institute endorsement or completed assurance is claimed. General reviews and readiness consulting are not GIPS verification. Confirm business capability, engagement terms, trademark wording and independence process before publishing. References: https://www.gipsstandards.org/standards/gips-standards-for-verifiers/ and https://www.gipsstandards.org/standards/gips-standards-for-firms/.

Contact uses the publicly listed Ragwar Tech email as a provisional shared contact; replace it with an approved Ragwar Analytics business address before deployment if desired. No data submission API, analytics tracking, accounts, upload or persistent storage. The form builds a non-confidential brief locally and opens the user's mail application only on explicit click. Confidential records must use a separately agreed secure channel. The emblem is a provisional CSS/SVG brand mark, not a supplied corporate logo.

## Review checks
Check mobile at 320 CSS px, 200% zoom, keyboard navigation and focus, form validation, copy fallback, email draft, no-JS email fallback, link routing, contrast and screen reader announcements. Manual browser/accessibility testing and legal/commercial review remain release gates. Do not treat this PR as a production release.
