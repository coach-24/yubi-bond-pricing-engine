from datetime import date
from decimal import Decimal

import pytest

from src.cashflows.scheduler import (
    CouponFrequency,
    generate_cash_flows,
)
from src.conventions.day_count import DayCountConvention
from src.pricing.discounting import (
    discount_factor,
    present_value,
    price_cash_flows,
)


def test_discount_factor_at_zero_yield():
    result = discount_factor(
        Decimal(0),
        Decimal(2),
        2,
    )

    assert result == Decimal(1)


def test_discount_factor_at_zero_time():
    result = discount_factor(
        Decimal("0.08"),
        Decimal(0),
        2,
    )

    assert result == Decimal(1)


def test_semiannual_discount_factor():
    result = discount_factor(
        Decimal("0.10"),
        Decimal(1),
        2,
    )

    expected = Decimal(1) / (Decimal("1.05") ** 2)

    assert result == expected


def test_present_value_of_single_cash_flow():
    result = present_value(
        cash_flow_amount=Decimal(1000),
        annual_yield=Decimal("0.10"),
        time_years=Decimal(1),
        compounding_frequency=2,
    )

    expected = Decimal(1000) / (Decimal("1.05") ** 2)

    assert result == expected


def test_negative_time_raises_error():
    with pytest.raises(ValueError):
        discount_factor(
            Decimal("0.08"),
            Decimal(-1),
        )


def test_invalid_compounding_frequency():
    with pytest.raises(ValueError):
        discount_factor(
            Decimal("0.08"),
            Decimal(1),
            0,
        )


def test_yield_outside_compounding_domain():
    with pytest.raises(ValueError):
        discount_factor(
            Decimal(-2),
            Decimal(1),
            2,
        )


def test_precision_must_be_at_least_16():
    with pytest.raises(ValueError):
        discount_factor(
            Decimal("0.08"),
            Decimal(1),
            precision=10,
        )


def test_bond_price_when_coupon_rate_equals_yield():
    cash_flows = generate_cash_flows(
        issue_date=date(2023, 1, 1),
        maturity_date=date(2024, 1, 1),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.10"),
        frequency=CouponFrequency.ANNUAL,
        convention=DayCountConvention.ACT_365F,
    )

    result = price_cash_flows(
        cash_flows=cash_flows,
        valuation_date=date(2023, 1, 1),
        annual_yield=Decimal("0.10"),
        convention=DayCountConvention.ACT_365F,
        compounding_frequency=1,
    )

    assert abs(result - Decimal(1000)) < Decimal("1e-25")


def test_cash_flow_before_valuation_date_is_rejected():
    cash_flows = generate_cash_flows(
        issue_date=date(2023, 1, 1),
        maturity_date=date(2024, 1, 1),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.ANNUAL,
        convention=DayCountConvention.ACT_365F,
    )

    with pytest.raises(ValueError):
        price_cash_flows(
            cash_flows=cash_flows,
            valuation_date=date(2024, 2, 1),
            annual_yield=Decimal("0.08"),
            convention=DayCountConvention.ACT_365F,
            compounding_frequency=1,
        )


def test_empty_cash_flows_are_rejected():
    with pytest.raises(ValueError):
        price_cash_flows(
            cash_flows=[],
            valuation_date=date(2024, 1, 1),
            annual_yield=Decimal("0.08"),
            convention=DayCountConvention.ACT_365F,
        )
