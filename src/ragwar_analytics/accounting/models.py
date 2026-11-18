"""Immutable, validated accounting records. Positive external flows are contributions."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum


def _amount(value: Decimal, *, positive: bool = False) -> None:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise TypeError("amount must be a finite Decimal")
    if positive and value <= 0:
        raise ValueError("amount must be positive")


def _timestamp(value: datetime) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must be timezone-aware")


def _identifier(value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("identifier must be nonempty")


def _currency(value: str) -> None:
    if not isinstance(value, str) or len(value) != 3 or not value.isalpha() or not value.isupper():
        raise ValueError("currency must be a three-letter uppercase code")


class FeeCategory(str, Enum):
    MANAGEMENT = "management"
    PERFORMANCE = "performance"
    ADVISORY = "advisory"
    SUBADVISORY = "subadvisory"
    TRANSACTION = "transaction"
    CUSTODY = "custody"
    ADMINISTRATION = "administration"
    TAX = "tax"
    FUND_EXPENSE = "fund_expense"
    BUNDLED = "bundled"
    OTHER = "other"


class FeeState(str, Enum):
    ACCRUED = "accrued"
    PAID = "paid"
    REVERSED = "reversed"


class FeeSource(str, Enum):
    ACTUAL = "actual"
    MODEL = "model"
    ESTIMATED = "estimated"


@dataclass(frozen=True, slots=True)
class Valuation:
    event_id: str
    portfolio_id: str
    at: datetime
    market_value: Decimal
    currency: str
    post_flow: bool
    source_id: str

    def __post_init__(self) -> None:
        for value in (self.event_id, self.portfolio_id, self.source_id):
            _identifier(value)
        _timestamp(self.at)
        _amount(self.market_value)
        _currency(self.currency)
        if type(self.post_flow) is not bool:
            raise TypeError("post_flow must be bool")


@dataclass(frozen=True, slots=True)
class CashFlow:
    event_id: str
    portfolio_id: str
    at: datetime
    amount: Decimal
    currency: str
    source_id: str
    external: bool = True

    def __post_init__(self) -> None:
        for value in (self.event_id, self.portfolio_id, self.source_id):
            _identifier(value)
        _timestamp(self.at)
        _amount(self.amount)
        _currency(self.currency)
        if type(self.external) is not bool:
            raise TypeError("external must be bool")


@dataclass(frozen=True, slots=True)
class FeeEvent:
    event_id: str
    portfolio_id: str
    at: datetime
    amount: Decimal
    currency: str
    category: FeeCategory
    state: FeeState
    source: FeeSource
    source_id: str
    included_in_nav: bool
    paid_externally: bool
    related_event_id: str | None = None

    def __post_init__(self) -> None:
        for value in (self.event_id, self.portfolio_id, self.source_id):
            _identifier(value)
        _timestamp(self.at)
        _amount(self.amount, positive=True)
        _currency(self.currency)
        if not isinstance(self.category, FeeCategory):
            raise TypeError("category must be FeeCategory")
        if not isinstance(self.state, FeeState):
            raise TypeError("state must be FeeState")
        if not isinstance(self.source, FeeSource):
            raise TypeError("source must be FeeSource")
        if type(self.included_in_nav) is not bool or type(self.paid_externally) is not bool:
            raise TypeError("fee flags must be bool")
        if self.related_event_id is not None:
            _identifier(self.related_event_id)
        if self.state is FeeState.REVERSED and self.related_event_id is None:
            raise ValueError("reversal must reference a prior fee event")
