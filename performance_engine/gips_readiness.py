"""Initial GIPS firm readiness workpapers; not a compliance determination."""
import re
from dataclasses import asdict, dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path

from .normalization import IDENTIFIER, digest

VERSION = "gips-firm-readiness-2020-draft-1"
SOURCE_SHA256 = "6984e2f6502b211f51ab5b458ed51772dd840a8b92f93050305f9e63e7071001"
SOURCE = "GIPS Standards Handbook for Firms, November 2020"
RELEASE = "HOLD_PENDING_INDEPENDENT_VALIDATION"


@dataclass(frozen=True)
class Rule:
    rule_id: str
    provision: str
    topic: str
    evidence_requested: str
    applicability: str = "firm"


# Original summaries and proposed workpaper prompts, not reproduced standard text.
RULES = (
    Rule("FIRM-001", "1.A.1", "Firm-wide scope", "Firm inventory, actual assets and scope reconciliation"),
    Rule("FIRM-002", "1.A.2", "Firm definition", "Organization chart, public identity and documented definition"),
    Rule("FIRM-003", "1.A.3", "Initial compliance period", "Inception, claimed period and historical compliance evidence"),
    Rule("FIRM-004", "1.A.4", "Applicable requirements", "Complete applicability inventory and updates review"),
    Rule("FIRM-005", "1.A.5", "Policies and monitoring", "Versioned policies, application evidence and guidance monitoring"),
    Rule("FIRM-006", "1.A.6", "Legal and regulatory requirements", "Jurisdiction inventory, applicable law review and monitoring"),
    Rule("FIRM-007", "1.A.7", "Fair presentation", "Report and marketing inventory, actual/hypothetical separation"),
    Rule("FIRM-008", "1.A.8", "No partial compliance claims", "Claim wording and scope review"),
    Rule("FIRM-009", "1.A.9", "Calculation-method claims", "Review performance claims and vendor representations"),
    Rule("FIRM-010", "1.A.20", "Material composite report errors", "Error policy, corrections and recipient delivery evidence",
         "composite_error"),
    Rule("CALC-001", "2.A.24", "Traditional composite portfolio TWR", "Monthly returns, flow policy, interim valuations, daily weighting and linking",
         "traditional_composite_twr"),
    Rule("CALC-002", "2.A.41", "Private-market composite portfolio TWR", "Quarterly returns, daily-weighted flows, policy and linking",
         "private_market_composite_twr"),
)

REPORT_SECTIONS = {
    ("composite", "twr"): 4,
    ("composite", "mwr"): 5,
    ("pooled_fund", "twr"): 6,
    ("pooled_fund", "mwr"): 7,
}


def report_section(report_type: str, return_method: str) -> int:
    try:
        return REPORT_SECTIONS[(report_type, return_method)]
    except KeyError:
        raise ValueError("Unsupported firm report type or return method") from None


@dataclass(frozen=True)
class Review:
    rule_id: str
    finding: str  # evidence_submitted, gap, not_applicable
    evidence_sha256: tuple[str, ...]
    reviewer_id: str
    rationale: str


def assess_readiness(organization_id: str, period_start: date, period_end: date,
                     reviews: list[Review]) -> dict:
    """Produce a bounded evidence inventory, never a compliance verdict.

    Evidence fingerprints are reviewer-supplied identifiers, not verified
    document contents or authenticated reviewer identities.
    """
    if not isinstance(organization_id, str) or not IDENTIFIER.fullmatch(organization_id):
        raise ValueError("Valid organization identifier required")
    if type(period_start) is not date or type(period_end) is not date or period_start > period_end:
        raise ValueError("Valid review period required")
    known = {r.rule_id: r for r in RULES}
    submitted: dict[str, Review] = {}
    for review in reviews:
        if not isinstance(review, Review) or review.rule_id not in known or review.rule_id in submitted:
            raise ValueError("Unknown or duplicate review rule")
        if review.finding not in ("evidence_submitted", "gap", "not_applicable"):
            raise ValueError("Unsupported review finding")
        if not isinstance(review.reviewer_id, str) or not IDENTIFIER.fullmatch(review.reviewer_id):
            raise ValueError("Reviewer identifier required")
        if not isinstance(review.rationale, str) or not review.rationale.strip():
            raise ValueError("Review rationale required")
        hashes = review.evidence_sha256
        if not isinstance(hashes, tuple) or any(not isinstance(h, str) or not re.fullmatch(r"[0-9a-f]{64}", h) for h in hashes):
            raise ValueError("Evidence fingerprints must be lowercase SHA-256 strings")
        if review.finding != "gap" and not hashes:
            raise ValueError("Evidence reference required for submission or non-applicability")
        if review.finding == "not_applicable" and known[review.rule_id].applicability == "firm":
            raise ValueError("Firm-wide baseline rules cannot be excluded by this prototype")
        submitted[review.rule_id] = review
    workpapers = []
    for rule in RULES:
        current_review = submitted.get(rule.rule_id)
        item = asdict(rule)
        item["status"] = ("NOT_ASSESSED" if current_review is None else
                          {"evidence_submitted": "EVIDENCE_REVIEW_REQUIRED",
                           "gap": "GAP_RECORDED",
                           "not_applicable": "APPLICABILITY_REVIEW_REQUIRED"}[current_review.finding])
        item["review"] = None if current_review is None else {
            **asdict(current_review),
            "evidence_sha256": sorted(set(current_review.evidence_sha256))}
        workpapers.append(item)
    counts = {status: sum(w["status"] == status for w in workpapers)
              for status in ("NOT_ASSESSED", "EVIDENCE_REVIEW_REQUIRED", "GAP_RECORDED", "APPLICABILITY_REVIEW_REQUIRED")}
    payload = {
        "schema": VERSION, "source": SOURCE, "source_sha256": SOURCE_SHA256,
        "organization_id": organization_id, "profile": "firm",
        "period_start": period_start.isoformat(), "period_end": period_end.isoformat(),
        "assessment_scope": "SELECTED_PROVISIONS_ONLY",
        "status": "READINESS_REVIEW_REQUIRED", "release_status": RELEASE,
        "counts": counts, "workpapers": workpapers,
        "limitations": ["Not an exhaustive requirements inventory",
                        "Evidence existence, sufficiency and reviewer identity not authenticated",
                        "No compliance or verification opinion",
                        "Confirm subsequent guidance and applicable effective dates"],
    }
    return {**payload, "evidence_sha256": digest(payload),
            "implementation_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}
