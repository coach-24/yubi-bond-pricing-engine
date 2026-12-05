from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from src.analytics.risk import calculate_risk_metrics
from src.cashflows.scheduler import (
    CouponFrequency,
    generate_cash_flows,
)
from src.conventions.day_count import (
    DayCountConvention,
    year_fraction,
)


def create_bond_flows(coupon_rate="0.08"):
    return generate_cash_flows(
        issue_date=date(2023, 1, 1),
        maturity_date=date(2025, 1, 1),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal(coupon_rate),
        frequency=CouponFrequency.ANNUAL,
        convention=DayCountConvention.ACT_365F,
    )


def calculate(flows, yield_rate="0.07"):
    return calculate_risk_metrics(
        cash_flows=flows,
        valuation_date=date(2023, 1, 1),
        annual_yield=Decimal(yield_rate),
        convention=DayCountConvention.ACT_365F,
        compounding_frequency=2,
    )


def test_risk_metrics_return_positive_values():
    result = calculate(create_bond_flows())

    assert result.dirty_price > 0
    assert result.macaulay_duration > 0
    assert result.modified_duration > 0
    assert result.convexity > 0


def test_modified_duration_is_less_than_macaulay_duration():
    result = calculate(create_bond_flows(), "0.07")

    assert result.modified_duration < result.macaulay_duration


def test_modified_duration_relationship():
    result = calculate(create_bond_flows(), "0.07")

    expected = result.macaulay_duration / (Decimal(1) + Decimal("0.07") / Decimal(2))

    assert abs(result.modified_duration - expected) < Decimal("1e-20")


def test_zero_coupon_duration_equals_maturity_time():
    flows = create_bond_flows("0")

    result = calculate_risk_metrics(
        flows,
        date(2023, 1, 1),
        Decimal(0),
        DayCountConvention.ACT_365F,
        compounding_frequency=2,
    )

    maturity_time = year_fraction(
        date(2023, 1, 1),
        date(2025, 1, 1),
        DayCountConvention.ACT_365F,
    )

    assert abs(result.macaulay_duration - maturity_time) < Decimal("1e-20")
    assert abs(result.modified_duration - maturity_time) < Decimal("1e-20")


def test_zero_yield_produces_valid_metrics():
    result = calculate(create_bond_flows(), "0")

    assert result.dirty_price > 0
    assert result.macaulay_duration > 0
    assert result.convexity > 0


def test_empty_cash_flows_are_rejected():
    with pytest.raises(ValueError):
        calculate_risk_metrics(
            [],
            date(2023, 1, 1),
            Decimal("0.07"),
            DayCountConvention.ACT_365F,
        )


def test_invalid_compounding_frequency_is_rejected():
    with pytest.raises(ValueError):
        calculate_risk_metrics(
            create_bond_flows(),
            date(2023, 1, 1),
            Decimal("0.07"),
            DayCountConvention.ACT_365F,
            compounding_frequency=0,
        )


def test_past_cash_flows_are_rejected():
    with pytest.raises(ValueError):
        calculate_risk_metrics(
            create_bond_flows(),
            date(2026, 1, 1),
            Decimal("0.07"),
            DayCountConvention.ACT_365F,
        )


def test_negative_cash_flows_are_rejected():
    flows = create_bond_flows()
    invalid_flows = [
        replace(flows[0], coupon_amount=Decimal(-100)),
        *flows[1:],
    ]

    with pytest.raises(ValueError):
        calculate_risk_metrics(
            invalid_flows,
            date(2023, 1, 1),
            Decimal("0.07"),
            DayCountConvention.ACT_365F,
        )
