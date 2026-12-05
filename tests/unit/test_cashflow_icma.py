from datetime import date
from decimal import Decimal

import pytest

from src.cashflows.scheduler import (
    CouponFrequency,
    StubConvention,
    generate_cash_flows,
)
from src.conventions.day_count import DayCountConvention


@pytest.mark.parametrize(
    ("stub", "issue", "maturity"),
    [
        (
            StubConvention.SHORT_FIRST,
            date(2024, 2, 15),
            date(2025, 1, 15),
        ),
        (
            StubConvention.LONG_FIRST,
            date(2024, 2, 15),
            date(2025, 1, 15),
        ),
        (
            StubConvention.SHORT_LAST,
            date(2024, 1, 15),
            date(2025, 2, 15),
        ),
        (
            StubConvention.LONG_LAST,
            date(2024, 1, 15),
            date(2025, 2, 15),
        ),
    ],
)
def test_icma_supports_all_stub_conventions(stub, issue, maturity):
    flows = generate_cash_flows(
        issue_date=issue,
        maturity_date=maturity,
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMIANNUAL,
        convention=DayCountConvention.ACT_ACT_ICMA,
        stub_convention=stub,
    )

    assert flows
    assert flows[0].accrual_start == issue
    assert flows[-1].accrual_end == maturity

    for flow in flows:
        assert flow.year_fraction > 0
        assert flow.coupon_amount == (
            Decimal(1000) * Decimal("0.08") * flow.year_fraction
        )

    assert sum(
        (flow.principal_amount for flow in flows),
        Decimal(0),
    ) == Decimal(1000)


def test_long_first_stub_uses_multiple_reference_periods():
    flows = generate_cash_flows(
        issue_date=date(2024, 2, 15),
        maturity_date=date(2025, 1, 15),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMIANNUAL,
        convention=DayCountConvention.ACT_ACT_ICMA,
        stub_convention=StubConvention.LONG_FIRST,
    )

    first_flow = flows[0]

    expected = Decimal(151) / (Decimal(182) * 2) + Decimal(184) / (Decimal(184) * 2)

    assert first_flow.accrual_start == date(2024, 2, 15)
    assert first_flow.accrual_end == date(2025, 1, 15)
    assert first_flow.year_fraction == expected


def test_long_last_stub_uses_multiple_reference_periods():
    flows = generate_cash_flows(
        issue_date=date(2024, 1, 15),
        maturity_date=date(2025, 2, 15),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMIANNUAL,
        convention=DayCountConvention.ACT_ACT_ICMA,
        stub_convention=StubConvention.LONG_LAST,
    )

    final_flow = flows[-1]

    expected = Decimal(184) / (Decimal(184) * 2) + Decimal(31) / (Decimal(181) * 2)

    assert final_flow.accrual_start == date(2024, 7, 15)
    assert final_flow.accrual_end == date(2025, 2, 15)
    assert final_flow.year_fraction == expected


def test_icma_preserves_business_day_adjustments():
    from src.conventions.business_days import (
        BusinessDayConvention,
        HolidayCalendar,
    )

    calendar = HolidayCalendar(
        holidays=frozenset(),
        weekend_days=frozenset({5, 6}),
    )

    flows = generate_cash_flows(
        issue_date=date(2024, 2, 15),
        maturity_date=date(2025, 1, 15),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMIANNUAL,
        convention=DayCountConvention.ACT_ACT_ICMA,
        business_day_convention=BusinessDayConvention.FOLLOWING,
        holiday_calendar=calendar,
    )

    for flow in flows:
        assert flow.year_fraction > 0
        assert flow.payment_date >= flow.accrual_end


def test_monthly_schedule_does_not_drift_after_february():
    flows = generate_cash_flows(
        issue_date=date(2025, 1, 30),
        maturity_date=date(2025, 4, 30),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.06"),
        frequency=CouponFrequency.MONTHLY,
        convention=DayCountConvention.ACT_365F,
    )

    assert [flow.accrual_end for flow in flows] == [
        date(2025, 2, 28),
        date(2025, 3, 30),
        date(2025, 4, 30),
    ]


def test_monthly_eom_schedule_preserves_month_end():
    flows = generate_cash_flows(
        issue_date=date(2025, 1, 31),
        maturity_date=date(2025, 4, 30),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.06"),
        frequency=CouponFrequency.MONTHLY,
        convention=DayCountConvention.ACT_365F,
    )

    assert [flow.accrual_end for flow in flows] == [
        date(2025, 2, 28),
        date(2025, 3, 31),
        date(2025, 4, 30),
    ]
