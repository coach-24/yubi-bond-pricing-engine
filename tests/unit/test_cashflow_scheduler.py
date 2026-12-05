from datetime import date
from decimal import Decimal

import pytest

from src.cashflows.scheduler import (
    CouponFrequency,
    generate_cash_flows,
)
from src.conventions.day_count import DayCountConvention


def test_semiannual_bond_generates_four_payments():
    flows = generate_cash_flows(
        issue_date=date(2024, 1, 1),
        maturity_date=date(2026, 1, 1),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMIANNUAL,
        convention=DayCountConvention.ACT_365F,
    )

    assert len(flows) == 4


def test_coupon_amount_is_calculated_correctly():
    flows = generate_cash_flows(
        date(2024, 1, 1),
        date(2025, 1, 1),
        Decimal(1000),
        Decimal("0.08"),
        CouponFrequency.SEMIANNUAL,
        DayCountConvention.ACT_365F,
    )

    assert flows[0].coupon_amount == (
        Decimal(1000) * Decimal("0.08") * (Decimal(182) / Decimal(365))
    )


def test_principal_repaid_only_at_maturity():
    flows = generate_cash_flows(
        date(2024, 1, 1),
        date(2026, 1, 1),
        Decimal(1000),
        Decimal("0.08"),
        CouponFrequency.SEMIANNUAL,
        DayCountConvention.ACT_365F,
    )

    assert sum(flow.principal_amount for flow in flows) == Decimal(1000)

    assert all(flow.principal_amount == Decimal(0) for flow in flows[:-1])

    assert flows[-1].principal_amount == Decimal(1000)


def test_final_payment_contains_coupon_and_principal():
    flows = generate_cash_flows(
        date(2024, 1, 1),
        date(2025, 1, 1),
        Decimal(1000),
        Decimal("0.08"),
        CouponFrequency.ANNUAL,
        DayCountConvention.ACT_365F,
    )

    assert flows[-1].total_amount == (flows[-1].coupon_amount + Decimal(1000))


def test_month_end_schedule_is_preserved():
    flows = generate_cash_flows(
        date(2024, 1, 31),
        date(2025, 1, 31),
        Decimal(1000),
        Decimal("0.06"),
        CouponFrequency.QUARTERLY,
        DayCountConvention.ACT_365F,
    )

    assert [flow.payment_date for flow in flows] == [
        date(2024, 4, 30),
        date(2024, 7, 31),
        date(2024, 10, 31),
        date(2025, 1, 31),
    ]


def test_invalid_maturity_date():
    with pytest.raises(ValueError):
        generate_cash_flows(
            date(2025, 1, 1),
            date(2024, 1, 1),
            Decimal(1000),
            Decimal("0.08"),
            CouponFrequency.ANNUAL,
            DayCountConvention.ACT_365F,
        )


def test_invalid_face_value():
    with pytest.raises(ValueError):
        generate_cash_flows(
            date(2024, 1, 1),
            date(2025, 1, 1),
            Decimal(0),
            Decimal("0.08"),
            CouponFrequency.ANNUAL,
            DayCountConvention.ACT_365F,
        )


def test_negative_coupon_rate():
    with pytest.raises(ValueError):
        generate_cash_flows(
            date(2024, 1, 1),
            date(2025, 1, 1),
            Decimal(1000),
            Decimal("-0.08"),
            CouponFrequency.ANNUAL,
            DayCountConvention.ACT_365F,
        )
