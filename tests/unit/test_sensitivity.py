from datetime import date
from decimal import Decimal

from src.analytics.sensitivity import calculate_sensitivity
from src.cashflows.scheduler import (
    CouponFrequency,
    generate_cash_flows,
)
from src.conventions.day_count import DayCountConvention


def test_dv01_and_stress_scenarios():
    flows = generate_cash_flows(
        issue_date=date(2023, 1, 1),
        maturity_date=date(2025, 1, 1),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.ANNUAL,
        convention=DayCountConvention.ACT_365F,
    )

    future_flows = [flow for flow in flows if flow.payment_date > date(2024, 1, 1)]

    result = calculate_sensitivity(
        cash_flows=future_flows,
        valuation_date=date(2024, 1, 1),
        annual_yield=Decimal("0.07"),
        convention=DayCountConvention.ACT_365F,
    )

    assert result.dv01 > 0
    assert len(result.stress_scenarios) == 3

    scenarios = {scenario.shock_bps: scenario for scenario in result.stress_scenarios}

    assert scenarios[-50].price_change > 0
    assert scenarios[50].price_change < 0
    assert scenarios[100].price_change < 0

    assert scenarios[100].stressed_price < scenarios[50].stressed_price
