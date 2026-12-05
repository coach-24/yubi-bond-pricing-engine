from datetime import date
from decimal import Decimal

from src.cashflows.scheduler import (
    CouponFrequency,
    StubConvention,
    generate_cash_flows,
)
from src.conventions.day_count import DayCountConvention


def generate(stub, issue, maturity):
    return generate_cash_flows(
        issue_date=issue,
        maturity_date=maturity,
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMIANNUAL,
        convention=DayCountConvention.ACT_365F,
        stub_convention=stub,
    )


def test_short_first_stub():
    flows = generate(
        StubConvention.SHORT_FIRST,
        date(2024, 2, 15),
        date(2025, 1, 15),
    )

    assert flows[0].accrual_start == date(2024, 2, 15)
    assert flows[0].accrual_end == date(2024, 7, 15)
    assert len(flows) == 2


def test_long_first_stub():
    flows = generate(
        StubConvention.LONG_FIRST,
        date(2024, 2, 15),
        date(2025, 1, 15),
    )

    assert flows[0].accrual_start == date(2024, 2, 15)
    assert flows[0].accrual_end == date(2025, 1, 15)
    assert len(flows) == 1


def test_short_last_stub():
    flows = generate(
        StubConvention.SHORT_LAST,
        date(2024, 1, 15),
        date(2025, 2, 15),
    )

    assert flows[-1].accrual_start == date(2025, 1, 15)
    assert flows[-1].accrual_end == date(2025, 2, 15)
    assert len(flows) == 3


def test_long_last_stub():
    flows = generate(
        StubConvention.LONG_LAST,
        date(2024, 1, 15),
        date(2025, 2, 15),
    )

    assert flows[-1].accrual_start == date(2024, 7, 15)
    assert flows[-1].accrual_end == date(2025, 2, 15)
    assert len(flows) == 2


def test_principal_paid_only_at_maturity():
    flows = generate(
        StubConvention.SHORT_FIRST,
        date(2024, 2, 15),
        date(2025, 1, 15),
    )

    assert sum(flow.principal_amount for flow in flows) == Decimal(1000)

    assert flows[-1].principal_amount == Decimal(1000)


def test_coupon_amount_uses_day_count_fraction():
    flows = generate(
        StubConvention.SHORT_FIRST,
        date(2024, 2, 15),
        date(2025, 1, 15),
    )

    for flow in flows:
        expected = Decimal(1000) * Decimal("0.08") * flow.year_fraction
        assert flow.coupon_amount == expected
