"""Draft universal entity schema; historical records use half-open intervals."""
import itertools
from dataclasses import dataclass
from datetime import date

from ..normalization import CURRENCY, IDENTIFIER

ENTITY_TYPES = frozenset(("SHARE_CLASS", "ACCOUNT", "MANDATE", "COMPOSITE", "PE_FUND",
                          "PE_ALLOCATION", "PE_INVESTMENT", "TOTAL_FUND", "STRATEGY", "MODEL"))
METHODS = frozenset(("NAV_TR", "TWR_DAILY", "TWR_DIETZ", "COMPOSITE_BMV",
                     "COMPOSITE_BMV_WCF", "COMPOSITE_AGGREGATE", "COMPOSITE_EW", "IRR", "MODEL"))
STATUS = frozenset(("ACTIVE", "CLOSED", "TERMINATED", "FUNDING", "HARVESTING"))
VERSION = "ragwar-performance-entity-v1-draft"


def identifier(value: str, length: int = 24) -> None:
    if not isinstance(value, str) or len(value) > length or not IDENTIFIER.fullmatch(value):
        raise ValueError("Invalid identifier")


def interval(start: date, end: date | None) -> None:
    if type(start) is not date or (end is not None and (type(end) is not date or end <= start)):
        raise ValueError("Expected nonempty half-open effective interval")


def active(start: date, end: date | None, at: date) -> bool:
    return start <= at and (end is None or at < end)


def overlaps(a, b) -> bool:
    return ((a.effective_to is None or b.effective_from < a.effective_to)
            and (b.effective_to is None or a.effective_from < b.effective_to))


@dataclass(frozen=True)
class PerformanceEntity:
    entity_id: str
    entity_type: str
    name: str
    base_currency: str
    inception_date: date
    effective_from: date
    effective_to: date | None
    default_return_method: str
    fee_basis: str
    actual_or_model: str
    valuation_frequency: str
    status: str
    source_system: str
    parent_entity_id: str | None = None
    owner_id: str | None = None
    termination_date: date | None = None

    def __post_init__(self):
        identifier(self.entity_id)
        for key in (self.parent_entity_id, self.owner_id):
            if key is not None:
                identifier(key)
        if self.parent_entity_id == self.entity_id:
            raise ValueError("Entity cannot parent itself")
        if self.entity_type not in ENTITY_TYPES or self.default_return_method not in METHODS:
            raise ValueError("Unknown entity type or default method")
        if not isinstance(self.name, str) or not self.name.strip() or len(self.name) > 200:
            raise ValueError("Invalid entity name")
        if not isinstance(self.base_currency, str) or not CURRENCY.fullmatch(self.base_currency):
            raise ValueError("Expected uppercase currency code")
        if self.fee_basis not in ("GROSS", "NET", "BOTH"):
            raise ValueError("Unknown default fee basis")
        if self.actual_or_model not in ("ACTUAL", "MODEL", "BACKTEST"):
            raise ValueError("Unknown actual/model flag")
        if self.entity_type == "MODEL" and self.actual_or_model == "ACTUAL":
            raise ValueError("Model must not be marked actual")
        if self.valuation_frequency not in ("DAILY", "MONTHLY", "QUARTERLY"):
            raise ValueError("Unknown valuation frequency")
        if self.status not in STATUS:
            raise ValueError("Unknown lifecycle status")
        if not isinstance(self.source_system, str) or not self.source_system.strip() or len(self.source_system) > 30:
            raise ValueError("Invalid source system")
        if type(self.inception_date) is not date:
            raise ValueError("Inception date required")
        interval(self.effective_from, self.effective_to)
        if self.termination_date is not None and (type(self.termination_date) is not date or self.termination_date < self.inception_date):
            raise ValueError("Invalid termination date")
        if self.status == "TERMINATED" and self.termination_date is None:
            raise ValueError("Termination date required")
        if self.entity_type in ("PE_ALLOCATION", "PE_INVESTMENT") and self.parent_entity_id is None:
            raise ValueError("PE fund parent required")


def validate_history(entities: tuple[PerformanceEntity, ...]) -> None:
    groups: dict[str, list[PerformanceEntity]] = {}
    for entity in entities:
        groups.setdefault(entity.entity_id, []).append(entity)
    for versions in groups.values():
        if len({v.entity_type for v in versions}) != 1:
            raise ValueError("Entity type is immutable")
        if len({v.inception_date for v in versions}) != 1:
            raise ValueError("Inception changes require separate correction procedure")
        ordered = sorted(versions, key=lambda e: e.effective_from)
        for a, b in itertools.pairwise(ordered):
            if overlaps(a, b):
                raise ValueError("Overlapping entity versions")
    # Validate each snapshot at all boundaries, including changes of a parent.
    boundaries = sorted({d for v in entities for d in (v.effective_from, v.effective_to) if d is not None})
    for at in boundaries:
        snapshot = {v.entity_id: v for v in entities if active(v.effective_from, v.effective_to, at)}
        for e in snapshot.values():
            if e.parent_entity_id is not None:
                parent = snapshot.get(e.parent_entity_id)
                if parent is None:
                    raise ValueError("Missing effective parent")
                if e.entity_type in ("PE_ALLOCATION", "PE_INVESTMENT") and parent.entity_type != "PE_FUND":
                    raise ValueError("PE parent must be PE_FUND")
            visited = {e.entity_id}
            node = e
            while node.parent_entity_id is not None:
                if node.parent_entity_id in visited:
                    raise ValueError("Entity hierarchy cycle")
                visited.add(node.parent_entity_id)
                next_node = snapshot.get(node.parent_entity_id)
                if next_node is None:
                    raise ValueError("Missing effective ancestor")
                node = next_node


def resolve_entity(entities: tuple[PerformanceEntity, ...], entity_id: str, at: date) -> PerformanceEntity:
    if type(at) is not date:
        raise ValueError("Valid as-of date required")
    validate_history(entities)
    matches = [v for v in entities if v.entity_id == entity_id and active(v.effective_from, v.effective_to, at)]
    if len(matches) != 1:
        raise ValueError("No unique effective entity")
    return matches[0]
