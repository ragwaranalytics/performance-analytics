"""Immutable policy contracts; these do not perform financial calculations."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum

from ragwar_analytics.accounting.models import FeeCategory


class TimingConvention(str, Enum):
    BEGINNING_OF_DAY = "beginning_of_day"
    END_OF_DAY = "end_of_day"
    ACTUAL_TIMESTAMP = "actual_timestamp"


class DayCountConvention(str, Enum):
    CALENDAR = "calendar"
    BUSINESS = "business"


@dataclass(frozen=True, slots=True)
class PolicyIdentity:
    policy_id: str
    version: int
    effective_from: date
    effective_until: date | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.policy_id, str) or not self.policy_id.strip():
            raise ValueError("policy_id must be nonempty")
        if type(self.version) is not int or self.version < 1:
            raise ValueError("version must be a positive integer")
        if not isinstance(self.effective_from, date):
            raise TypeError("effective_from must be a date")
        if self.effective_until is not None:
            if not isinstance(self.effective_until, date):
                raise TypeError("effective_until must be a date")
            if self.effective_until <= self.effective_from:
                raise ValueError("effective_until must follow effective_from")

    def applies_on(self, day: date) -> bool:
        return self.effective_from <= day and (
            self.effective_until is None or day < self.effective_until
        )


@dataclass(frozen=True, slots=True)
class CashFlowWeightingPolicy:
    identity: PolicyIdentity
    timing: TimingConvention
    day_count: DayCountConvention

    def __post_init__(self) -> None:
        if not isinstance(self.identity, PolicyIdentity):
            raise TypeError("identity must be PolicyIdentity")
        if not isinstance(self.timing, TimingConvention):
            raise TypeError("timing must be TimingConvention")
        if not isinstance(self.day_count, DayCountConvention):
            raise TypeError("day_count must be DayCountConvention")


@dataclass(frozen=True, slots=True)
class LargeCashFlowPolicy:
    identity: PolicyIdentity
    threshold_fraction: Decimal
    aggregate_same_day: bool
    absolute_flows: bool

    def __post_init__(self) -> None:
        if not isinstance(self.identity, PolicyIdentity):
            raise TypeError("identity must be PolicyIdentity")
        if not isinstance(self.threshold_fraction, Decimal) or not self.threshold_fraction.is_finite():
            raise TypeError("threshold_fraction must be finite Decimal")
        if not Decimal("0") < self.threshold_fraction <= Decimal("1"):
            raise ValueError("threshold_fraction must be in (0, 1]")
        if type(self.aggregate_same_day) is not bool or type(self.absolute_flows) is not bool:
            raise TypeError("aggregation flags must be bool")


@dataclass(frozen=True, slots=True)
class FeeTreatmentPolicy:
    identity: PolicyIdentity
    gross_deducted: frozenset[FeeCategory]
    net_deducted: frozenset[FeeCategory]

    def __post_init__(self) -> None:
        if not isinstance(self.identity, PolicyIdentity):
            raise TypeError("identity must be PolicyIdentity")
        if not isinstance(self.gross_deducted, frozenset) or not isinstance(
            self.net_deducted, frozenset
        ):
            raise TypeError("fee categories must be frozensets")
        if any(not isinstance(item, FeeCategory) for item in self.gross_deducted | self.net_deducted):
            raise TypeError("fee treatment must use FeeCategory members")
        if not self.gross_deducted <= self.net_deducted:
            raise ValueError("net fee deductions must include all gross deductions")
