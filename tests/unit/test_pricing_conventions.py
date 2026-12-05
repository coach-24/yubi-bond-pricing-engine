from datetime import date
from decimal import Decimal

import pytest

from src.cashflows.scheduler import (
    CouponFrequency,
    generate_cash_flows,
)
from src.conventions.day_count import DayCountConvention
from src.pricing.accrued_interest import calculate_accrued_interest
from src.pricing.clean_price import calculate_clean_price


def create_flows():
    return generate_cash_flows(
        issue_date=date(2023, 1, 1),
        maturity_date=date(2025, 1, 1),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.ANNUAL,
        convention=DayCountConvention.ACT_365F,
    )


def test_accrued_interest_at_issue_date_is_zero():
    result = calculate_accrued_interest(
        create_flows(),
        date(2023, 1, 1),
        DayCountConvention.ACT_365F,
    )
    assert result == Decimal(0)


def test_accrued_interest_on_coupon_date_is_zero():
    result = calculate_accrued_interest(
        create_flows(),
        date(2024, 1, 1),
        DayCountConvention.ACT_365F,
    )
    assert result == Decimal(0)


def test_accrued_interest_between_coupon_dates_is_positive():
    result = calculate_accrued_interest(
        create_flows(),
        date(2024, 7, 1),
        DayCountConvention.ACT_365F,
    )
    assert result > Decimal(0)


def test_accrued_interest_is_less_than_full_coupon():
    flows = create_flows()
    result = calculate_accrued_interest(
        flows,
        date(2024, 7, 1),
        DayCountConvention.ACT_365F,
    )
    assert result < flows[1].coupon_amount


def test_accrued_interest_at_maturity_is_rejected():
    with pytest.raises(ValueError):
        calculate_accrued_interest(
            create_flows(),
            date(2025, 1, 1),
            DayCountConvention.ACT_365F,
        )


def test_empty_cash_flows_are_rejected():
    with pytest.raises(ValueError):
        calculate_accrued_interest(
            [],
            date(2024, 1, 1),
            DayCountConvention.ACT_365F,
        )


def test_clean_price_calculation():
    result = calculate_clean_price(
        Decimal(1050),
        Decimal(25),
    )
    assert result == Decimal(1025)


def test_zero_accrued_interest_keeps_prices_equal():
    result = calculate_clean_price(
        Decimal(1000),
        Decimal(0),
    )
    assert result == Decimal(1000)


def test_negative_accrued_interest_is_rejected():
    with pytest.raises(ValueError):
        calculate_clean_price(
            Decimal(1000),
            Decimal(-10),
        )


def test_non_positive_dirty_price_is_rejected():
    with pytest.raises(ValueError):
        calculate_clean_price(
            Decimal(0),
            Decimal(10),
        )
