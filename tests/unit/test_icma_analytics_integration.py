from datetime import date
from decimal import Decimal

from src.analytics.risk import calculate_risk_metrics
from src.analytics.sensitivity import calculate_sensitivity
from src.cashflows.scheduler import CouponFrequency, generate_cash_flows
from src.conventions.day_count import DayCountConvention
from src.pricing.discounting import price_cash_flows
from src.pricing.ytm import yield_to_maturity


def _irregular_icma_flows():
    return generate_cash_flows(
        issue_date=date(2023, 2, 15),
        maturity_date=date(2025, 1, 15),
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        frequency=CouponFrequency.SEMIANNUAL,
        convention=DayCountConvention.ACT_ACT_ICMA,
    )


def test_icma_pricing_ytm_risk_and_sensitivity_share_discount_time():
    flows = _irregular_icma_flows()
    valuation_date = date(2024, 4, 15)
    annual_yield = Decimal("0.065")
    future_flows = [flow for flow in flows if flow.payment_date > valuation_date]

    price = price_cash_flows(
        future_flows,
        valuation_date,
        annual_yield,
        DayCountConvention.ACT_ACT_ICMA,
    )
    recovered_yield = yield_to_maturity(
        future_flows,
        valuation_date,
        price,
        DayCountConvention.ACT_ACT_ICMA,
    )
    risk = calculate_risk_metrics(
        future_flows,
        valuation_date,
        annual_yield,
        DayCountConvention.ACT_ACT_ICMA,
    )
    sensitivity = calculate_sensitivity(
        future_flows,
        valuation_date,
        annual_yield,
        DayCountConvention.ACT_ACT_ICMA,
    )

    assert abs(recovered_yield - annual_yield) < Decimal("1e-8")
    assert risk.dirty_price == price
    assert risk.macaulay_duration > 0
    assert risk.convexity > 0
    assert sensitivity.dv01 > 0


def test_icma_delayed_payment_discounting_extends_coupon_anchor():
    flows = _irregular_icma_flows()
    last = flows[-1]
    delayed = last.__class__(
        accrual_start=last.accrual_start,
        accrual_end=last.accrual_end,
        payment_date=date(2025, 7, 15),
        year_fraction=last.year_fraction,
        coupon_amount=last.coupon_amount,
        principal_amount=last.principal_amount,
        reference_periods=last.reference_periods,
        coupon_frequency=last.coupon_frequency,
    )
    valuation_date = date(2024, 4, 15)

    result = price_cash_flows(
        [delayed],
        valuation_date,
        Decimal("0.05"),
        DayCountConvention.ACT_ACT_ICMA,
    )

    assert result > 0
