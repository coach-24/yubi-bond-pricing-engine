from datetime import date
from decimal import Decimal

import pytest

from src.cashflows.scheduler import (
    CouponFrequency,
    generate_cash_flows,
)
from src.conventions.day_count import DayCountConvention
from src.pricing.discounting import price_cash_flows
from src.pricing.ytm import yield_to_maturity


def create_test_bond(coupon_rate="0.10"):
    return generate_cash_flows(
        issue_date=date(2023, 1, 1),
        maturity_date=date(2025, 1, 1),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal(coupon_rate),
        frequency=CouponFrequency.ANNUAL,
        convention=DayCountConvention.ACT_365F,
    )


def test_ytm_of_par_bond():
    flows = generate_cash_flows(
        issue_date=date(2023, 1, 1),
        maturity_date=date(2024, 1, 1),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.10"),
        frequency=CouponFrequency.ANNUAL,
        convention=DayCountConvention.ACT_365F,
    )
    result = yield_to_maturity(
        flows,
        date(2023, 1, 1),
        Decimal(1000),
        DayCountConvention.ACT_365F,
        compounding_frequency=1,
    )
    assert abs(result - Decimal("0.10")) < Decimal("0.00000001")


def test_solver_recovers_known_yield():
    flows = create_test_bond("0.08")
    known_price = price_cash_flows(
        flows,
        date(2023, 1, 1),
        Decimal("0.12"),
        DayCountConvention.ACT_365F,
        compounding_frequency=1,
    )
    result = yield_to_maturity(
        flows,
        date(2023, 1, 1),
        known_price,
        DayCountConvention.ACT_365F,
        compounding_frequency=1,
    )
    assert abs(result - Decimal("0.12")) < Decimal("0.00000001")


def test_zero_coupon_bond_ytm():
    flows = create_test_bond("0")
    known_price = price_cash_flows(
        flows,
        date(2023, 1, 1),
        Decimal("0.10"),
        DayCountConvention.ACT_365F,
        compounding_frequency=1,
    )
    result = yield_to_maturity(
        flows,
        date(2023, 1, 1),
        known_price,
        DayCountConvention.ACT_365F,
        compounding_frequency=1,
    )
    assert abs(result - Decimal("0.10")) < Decimal("0.00000001")


def test_discount_bond_has_higher_ytm_than_coupon():
    flows = create_test_bond("0.08")
    result = yield_to_maturity(
        flows,
        date(2023, 1, 1),
        Decimal(950),
        DayCountConvention.ACT_365F,
        compounding_frequency=1,
    )
    assert result > Decimal("0.08")


def test_premium_bond_has_lower_ytm_than_coupon():
    flows = create_test_bond("0.08")
    result = yield_to_maturity(
        flows,
        date(2023, 1, 1),
        Decimal(1050),
        DayCountConvention.ACT_365F,
        compounding_frequency=1,
    )
    assert result < Decimal("0.08")


def test_empty_cash_flows_are_rejected():
    with pytest.raises(ValueError):
        yield_to_maturity(
            [],
            date(2023, 1, 1),
            Decimal(1000),
            DayCountConvention.ACT_365F,
        )


def test_non_positive_target_price_is_rejected():
    with pytest.raises(ValueError):
        yield_to_maturity(
            create_test_bond(),
            date(2023, 1, 1),
            Decimal(0),
            DayCountConvention.ACT_365F,
        )


def test_invalid_compounding_frequency_is_rejected():
    with pytest.raises(ValueError):
        yield_to_maturity(
            create_test_bond(),
            date(2023, 1, 1),
            Decimal(1000),
            DayCountConvention.ACT_365F,
            compounding_frequency=0,
        )


def test_cash_flows_before_valuation_date_are_rejected():
    with pytest.raises(ValueError):
        yield_to_maturity(
            create_test_bond(),
            date(2026, 1, 1),
            Decimal(1000),
            DayCountConvention.ACT_365F,
        )


def test_solver_rejects_non_positive_cash_flows():
    from dataclasses import replace

    flows = create_test_bond()
    invalid_flows = [
        replace(flows[0], coupon_amount=Decimal(-2000)),
        *flows[1:],
    ]

    with pytest.raises(ValueError):
        yield_to_maturity(
            invalid_flows,
            date(2023, 1, 1),
            Decimal(1000),
            DayCountConvention.ACT_365F,
        )
