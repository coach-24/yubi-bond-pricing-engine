from datetime import date
from decimal import Decimal
from itertools import pairwise

import pytest

from src.cashflows.scheduler import (
    CouponFrequency,
    StubConvention,
    generate_cash_flows,
)
from src.conventions.day_count import DayCountConvention

FACE_VALUE = Decimal(100000)
COUPON_RATE = Decimal("0.08")


@pytest.mark.parametrize(
    "issue_date,maturity_date,stub",
    [
        (
            date(2024, 1, 15),
            date(2025, 1, 15),
            StubConvention.SHORT_FIRST,
        ),
        (
            date(2024, 2, 15),
            date(2025, 1, 15),
            StubConvention.SHORT_FIRST,
        ),
        (
            date(2024, 2, 15),
            date(2025, 1, 15),
            StubConvention.LONG_FIRST,
        ),
        (
            date(2024, 1, 15),
            date(2025, 2, 15),
            StubConvention.SHORT_LAST,
        ),
        (
            date(2024, 1, 15),
            date(2025, 2, 15),
            StubConvention.LONG_LAST,
        ),
    ],
)
def test_cashflow_schedule_invariants(
    issue_date,
    maturity_date,
    stub,
):
    flows = generate_cash_flows(
        issue_date=issue_date,
        maturity_date=maturity_date,
        face_value=FACE_VALUE,
        annual_coupon_rate=COUPON_RATE,
        frequency=CouponFrequency.SEMIANNUAL,
        convention=DayCountConvention.ACT_365F,
        stub_convention=stub,
    )

    assert flows, "Schedule must contain cash flows."

    # Invariant 1: Schedule starts at issue date.
    assert flows[0].accrual_start == issue_date

    # Invariant 2: Schedule ends at maturity date.
    assert flows[-1].accrual_end == maturity_date

    # Invariant 3: No missing or overlapping accrual periods.
    for previous, current in pairwise(flows):
        assert previous.accrual_end == current.accrual_start

    # Invariant 4: Every accrual period has positive length.
    for flow in flows:
        assert flow.accrual_end > flow.accrual_start
        assert flow.year_fraction > 0

    # Invariant 5: Payment dates match accrual end dates.
    for flow in flows:
        assert flow.payment_date == flow.accrual_end

    # Invariant 6: Payment dates are chronological.
    payment_dates = [flow.payment_date for flow in flows]
    assert payment_dates == sorted(payment_dates)
    assert len(payment_dates) == len(set(payment_dates))

    # Invariant 7: Coupon calculation follows day-count fraction.
    for flow in flows:
        expected_coupon = FACE_VALUE * COUPON_RATE * flow.year_fraction
        assert flow.coupon_amount == expected_coupon

    # Invariant 8: Principal is repaid exactly once.
    principal_payments = [
        flow.principal_amount for flow in flows if flow.principal_amount > 0
    ]

    assert principal_payments == [FACE_VALUE]

    # Invariant 9: Total principal equals face value.
    total_principal = sum(
        (flow.principal_amount for flow in flows),
        Decimal(0),
    )
    assert total_principal == FACE_VALUE

    # Invariant 10: Principal is paid only at maturity.
    for flow in flows[:-1]:
        assert flow.principal_amount == Decimal(0)

    assert flows[-1].principal_amount == FACE_VALUE
