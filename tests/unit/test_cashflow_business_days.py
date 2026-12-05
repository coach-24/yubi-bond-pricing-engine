from datetime import date
from decimal import Decimal

import pytest

from src.cashflows.scheduler import (
    CouponFrequency,
    generate_cash_flows,
)
from src.conventions.business_days import (
    BusinessDayConvention,
    HolidayCalendar,
)
from src.conventions.day_count import DayCountConvention


@pytest.fixture
def calendar():
    return HolidayCalendar(
        holidays=frozenset(
            {
                date(2025, 1, 1),
                date(2025, 1, 26),
            }
        ),
        weekend_days=frozenset({5, 6}),
    )


@pytest.fixture
def schedule_args():
    return {
        "issue_date": date(2025, 1, 31),
        "maturity_date": date(2026, 1, 31),
        "face_value": Decimal(1000),
        "annual_coupon_rate": Decimal("0.08"),
        "frequency": CouponFrequency.ANNUAL,
        "convention": DayCountConvention.ACT_365F,
    }


def test_default_payment_date_remains_unadjusted(schedule_args):
    flows = generate_cash_flows(**schedule_args)

    assert len(flows) == 1
    assert flows[0].accrual_end == date(2026, 1, 31)
    assert flows[0].payment_date == date(2026, 1, 31)


def test_following_adjusts_payment_date_only(schedule_args, calendar):
    flows = generate_cash_flows(
        **schedule_args,
        business_day_convention=BusinessDayConvention.FOLLOWING,
        holiday_calendar=calendar,
    )

    flow = flows[0]

    assert flow.accrual_end == date(2026, 1, 31)
    assert flow.payment_date == date(2026, 2, 2)
    assert flow.year_fraction == Decimal(1)
    assert flow.coupon_amount == Decimal("80.00")
    assert flow.principal_amount == Decimal(1000)


def test_modified_following_adjusts_payment_date(schedule_args, calendar):
    flows = generate_cash_flows(
        **schedule_args,
        business_day_convention=BusinessDayConvention.MODIFIED_FOLLOWING,
        holiday_calendar=calendar,
    )

    assert flows[0].payment_date == date(2026, 1, 30)
    assert flows[0].accrual_end == date(2026, 1, 31)


def test_payment_lag_applied_after_adjustment(schedule_args, calendar):
    flows = generate_cash_flows(
        **schedule_args,
        business_day_convention=BusinessDayConvention.FOLLOWING,
        holiday_calendar=calendar,
        payment_lag_business_days=2,
    )

    assert flows[0].payment_date == date(2026, 2, 4)


def test_business_day_convention_requires_calendar(schedule_args):
    with pytest.raises(ValueError, match="holiday calendar"):
        generate_cash_flows(
            **schedule_args,
            business_day_convention=BusinessDayConvention.FOLLOWING,
        )


def test_payment_lag_requires_calendar(schedule_args):
    with pytest.raises(ValueError, match="holiday calendar"):
        generate_cash_flows(
            **schedule_args,
            payment_lag_business_days=2,
        )


def test_negative_payment_lag_rejected(schedule_args, calendar):
    with pytest.raises(ValueError, match="non-negative integer"):
        generate_cash_flows(
            **schedule_args,
            holiday_calendar=calendar,
            payment_lag_business_days=-1,
        )
