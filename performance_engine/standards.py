"""Draft reference selection and applicability evidence, never release authority.

Catalog entries identify candidate references from the project register.
They do not establish current official publication status or client applicability.
"""
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

SCHEMA = "ragwar-standards-selection-v1"
CATALOG_VERSION = "2026-12-07-draft-1"


@dataclass(frozen=True)
class Reference:
    reference_id: str
    version: str
    domain: str
    profile: str
    official_url: str
    review_note: str
    earliest_effective_date: date | None = None


ILPA = "https://ilpa.org/"
GIPS = "https://www.gipsstandards.org/"

CATALOG = (
    Reference("ILPA-PT", "v1.1 (2025 package)", "performance", "private_markets",
              ILPA, "Confirm methodology edition and reporting-period applicability."),
    Reference("ILPA-RT-LEGACY", "v1.1 (2016)", "fee_reporting", "private_markets",
              ILPA, "Historical reporting only; confirm applicable LPA and reporting version."),
    Reference("ILPA-RT-NEXT", "v2.0 (2025)", "fee_reporting", "private_markets",
              ILPA, "Obtain full source package and confirm transition criteria."),
    Reference("ILPA-CCD-LEGACY", "v1.2", "capital_notice", "private_markets",
              ILPA, "Historical notice schema; confirm source mapping and settlement evidence."),
    Reference("ILPA-CCD-NEXT", "v2.0", "capital_notice", "private_markets",
              ILPA, "Obtain full source package and confirm phased adoption criteria."),
    Reference("GIPS-V-FIRM", "edition to be confirmed", "verification", "firm",
              GIPS, "Confirm applicable verifier and firm standards, periods and independence."),
    Reference("GIPS-V-AO", "2026 cover; edition to be confirmed", "verification", "asset_owner",
              GIPS, "Confirm authoritative edition, including uploaded cover ambiguity.",
              date(2026, 1, 1)),
    Reference("GIPS-V-FMP", "2026 edition", "verification", "uk_fiduciary_manager",
              GIPS, "Confirm assets subject to Part 6 of UK CMA Order and applicable criteria.",
              date(2026, 1, 1)),
)


def _digest(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")).hexdigest()


def assess_reference(reference_id: str, *, profile: str, domain: str,
                     period_start: date, period_end: date,
                     uk_cma_part6: bool | None = None) -> dict:
    """Screen reference selection for obvious mismatches.

    All results remain HOLD; review is not approval. An effective-date
    mismatch is routed for review rather than selecting an older edition.
    """
    if type(period_start) is not date or type(period_end) is not date or period_start > period_end:
        raise ValueError("Valid reporting period required")
    if uk_cma_part6 is not None and type(uk_cma_part6) is not bool:
        raise ValueError("UK CMA scope must be true, false or unknown")
    reference = next((r for r in CATALOG if r.reference_id == reference_id), None)
    reasons = []
    if reference is None:
        reasons.append("UNKNOWN_REFERENCE")
    else:
        if reference.profile != profile:
            reasons.append("PROFILE_MISMATCH")
        if reference.domain != domain:
            reasons.append("DOMAIN_MISMATCH")
        if reference.earliest_effective_date and period_start < reference.earliest_effective_date:
            reasons.append("PERIOD_PRECEDES_STATED_EFFECTIVE_DATE_REVIEW")
        if reference.reference_id == "GIPS-V-FMP" and uk_cma_part6 is not True:
            reasons.append("UK_CMA_SCOPE_NOT_ESTABLISHED")
    reasons.append("INDEPENDENT_APPLICABILITY_APPROVAL_REQUIRED")
    payload = {
        "schema": SCHEMA, "catalog_version": CATALOG_VERSION,
        "reference_id": reference_id, "profile": profile, "domain": domain,
        "period_start": period_start.isoformat(), "period_end": period_end.isoformat(),
        "uk_cma_part6": uk_cma_part6,
        "reference": None if reference is None else {
            "version": reference.version, "official_url": reference.official_url,
            "review_note": reference.review_note,
            "stated_effective_date": (reference.earliest_effective_date.isoformat()
                                      if reference.earliest_effective_date else None),
        },
        "selection_status": "NEEDS_REVIEW" if len(reasons) == 1 else "BLOCKED",
        "reasons": reasons,
        "release_status": "HOLD_PENDING_INDEPENDENT_VALIDATION",
    }
    return {**payload, "evidence_sha256": _digest(payload),
            "implementation_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}
