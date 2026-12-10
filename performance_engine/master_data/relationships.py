"""Separate effective-dated analytical relationships, not entity hierarchy."""
import itertools
from dataclasses import dataclass
from datetime import date

from .entities import active, identifier, interval, overlaps, validate_history

ROLES = frozenset(("PRIMARY", "SECONDARY", "REGULATORY", "RISK_FREE", "PEER_PROXY"))


@dataclass(frozen=True)
class CompositeMembership:
    member_id: str
    composite_id: str
    effective_from: date
    effective_to: date | None

    def __post_init__(self):
        identifier(self.member_id)
        identifier(self.composite_id)
        if self.member_id == self.composite_id:
            raise ValueError("Self membership")
        interval(self.effective_from, self.effective_to)


@dataclass(frozen=True)
class BenchmarkAssignment:
    entity_id: str
    index_id: str
    role: str
    effective_from: date
    effective_to: date | None

    def __post_init__(self):
        identifier(self.entity_id)
        identifier(self.index_id, 20)
        if self.role not in ROLES:
            raise ValueError("Unsupported benchmark role; blended definitions pending")
        interval(self.effective_from, self.effective_to)


def _nonoverlapping(rows, key):
    groups = {}
    for row in rows:
        groups.setdefault(key(row), []).append(row)
    for group in groups.values():
        ordered = sorted(group, key=lambda r: r.effective_from)
        if any(overlaps(a, b) for a, b in itertools.pairwise(ordered)):
            raise ValueError("Overlapping relationship versions")


def _ensure_coverage(entities, entity_id, row, predicate):
    versions = [v for v in entities if v.entity_id == entity_id]
    points = {row.effective_from}
    points.update(d for v in versions for d in (v.effective_from, v.effective_to)
                  if d is not None and active(row.effective_from, row.effective_to, d))
    for at in sorted(points):
        matches = [v for v in versions if active(v.effective_from, v.effective_to, at)]
        if len(matches) != 1 or not predicate(matches[0]):
            raise ValueError("Relationship endpoint missing or wrong type during interval")


def validate_memberships(entities, memberships):
    validate_history(entities)
    _nonoverlapping(memberships, lambda m: (m.member_id, m.composite_id))
    for row in memberships:
        _ensure_coverage(entities, row.member_id, row, lambda e: e.actual_or_model == "ACTUAL" and e.entity_type in
                         ("SHARE_CLASS", "ACCOUNT", "MANDATE", "PE_FUND", "TOTAL_FUND"))
        _ensure_coverage(entities, row.composite_id, row, lambda e: e.entity_type == "COMPOSITE" and e.actual_or_model == "ACTUAL")


def validate_benchmarks(entities, assignments, index_ids):
    validate_history(entities)
    for row in assignments:
        if row.index_id not in index_ids:
            raise ValueError("Unknown index")
        _ensure_coverage(entities, row.entity_id, row, lambda e: True)
    _nonoverlapping(assignments, lambda r: (r.entity_id, r.role) if r.role in ("PRIMARY", "RISK_FREE")
                    else (r.entity_id, r.role, r.index_id))


def primary_benchmark(entities, assignments, index_ids, entity_id, at):
    if type(at) is not date:
        raise ValueError("Valid as-of date required")
    validate_benchmarks(entities, assignments, index_ids)
    matches = [r for r in assignments if r.entity_id == entity_id and r.role == "PRIMARY"
               and active(r.effective_from, r.effective_to, at)]
    if len(matches) != 1:
        raise ValueError("No unique primary benchmark; review required")
    return matches[0]
