"""Contract-level tests: valid records, rejected ambiguity, immutable policies."""

from dataclasses import FrozenInstanceError
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from ragwar_analytics.accounting import (
    CashFlow,
    FeeCategory,
    FeeEvent,
    FeeSource,
    FeeState,
    Valuation,
)
from ragwar_analytics.policies import (
    CashFlowWeightingPolicy,
    DayCountConvention,
    FeeTreatmentPolicy,
    LargeCashFlowPolicy,
    PolicyIdentity,
    TimingConvention,
)

NOW = datetime(2026, 10, 27, tzinfo=timezone.utc)


def test_cash_flow_is_signed_and_immutable() -> None:
    flow = CashFlow("flow-1", "p1", NOW, Decimal("-50"), "USD", "ledger-1")
    assert flow.amount == Decimal("-50")
    with pytest.raises(FrozenInstanceError):
        flow.amount = Decimal("0")  # type: ignore[misc]


@pytest.mark.parametrize("bad", [1, 1.0, True, Decimal("NaN"), Decimal("Infinity")])
def test_cash_flow_rejects_non_decimal_or_nonfinite_amount(bad: object) -> None:
    with pytest.raises(TypeError):
        CashFlow("f", "p", NOW, bad, "USD", "s")  # type: ignore[arg-type]


def test_valuation_requires_explicit_timing_and_timezone() -> None:
    valuation = Valuation("v", "p", NOW, Decimal("100"), "USD", True, "s")
    assert valuation.post_flow
    with pytest.raises(ValueError, match="timezone-aware"):
        Valuation("v", "p", datetime(2026, 10, 27), Decimal("100"), "USD", True, "s")
    with pytest.raises(TypeError, match="post_flow"):
        Valuation("v", "p", NOW, Decimal("100"), "USD", 1, "s")  # type: ignore[arg-type]


def test_fee_reversal_requires_reference_and_fee_not_external_flow() -> None:
    with pytest.raises(ValueError, match="reference"):
        FeeEvent(
            "fee", "p", NOW, Decimal("2"), "USD", FeeCategory.MANAGEMENT,
            FeeState.REVERSED, FeeSource.ACTUAL, "ledger", True, False,
        )
    fee = FeeEvent(
        "fee", "p", NOW, Decimal("2"), "USD", FeeCategory.MANAGEMENT,
        FeeState.PAID, FeeSource.ACTUAL, "ledger", True, False,
    )
    assert not isinstance(fee, CashFlow)


def test_policy_identity_effective_until_is_exclusive() -> None:
    identity = PolicyIdentity("weighting", 1, date(2026, 1, 1), date(2027, 1, 1))
    assert identity.applies_on(date(2026, 12, 31))
    assert not identity.applies_on(date(2027, 1, 1))
    with pytest.raises(ValueError):
        PolicyIdentity("weighting", True, date(2026, 1, 1))  # type: ignore[arg-type]


def test_weighting_policy_is_explicit_and_immutable() -> None:
    identity = PolicyIdentity("weighting", 1, date(2026, 1, 1))
    policy = CashFlowWeightingPolicy(
        identity, TimingConvention.END_OF_DAY, DayCountConvention.CALENDAR
    )
    assert policy.timing is TimingConvention.END_OF_DAY
    with pytest.raises(FrozenInstanceError):
        policy.timing = TimingConvention.BEGINNING_OF_DAY  # type: ignore[misc]


def test_large_flow_policy_rejects_invalid_threshold() -> None:
    identity = PolicyIdentity("large-flow", 1, date(2026, 1, 1))
    with pytest.raises(ValueError):
        LargeCashFlowPolicy(identity, Decimal("0"), True, True)
    with pytest.raises(TypeError):
        LargeCashFlowPolicy(identity, 0.1, True, True)  # type: ignore[arg-type]


def test_net_fee_policy_cannot_omit_gross_deductions() -> None:
    identity = PolicyIdentity("fees", 1, date(2026, 1, 1))
    with pytest.raises(ValueError):
        FeeTreatmentPolicy(
            identity,
            frozenset({FeeCategory.TRANSACTION}),
            frozenset({FeeCategory.MANAGEMENT}),
        )
    valid = FeeTreatmentPolicy(
        identity,
        frozenset({FeeCategory.TRANSACTION}),
        frozenset({FeeCategory.TRANSACTION, FeeCategory.MANAGEMENT}),
    )
    assert FeeCategory.MANAGEMENT in valid.net_deducted
