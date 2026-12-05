
from datetime import date
from decimal import Decimal, localcontext

from src.cashflows.scheduler import CashFlow
from src.conventions.day_count import DayCountConvention
from src.pricing.discounting import (
    discount_factor,
    price_cash_flows,
)
from src.pricing.ytm import yield_to_maturity


def build_golden_cash_flows():
    """Two annual payments with a known 8% coupon."""
    return [
        CashFlow(
            accrual_start=date(2025, 1, 1),
            accrual_end=date(2026, 1, 1),
            payment_date=date(2026, 1, 1),
            year_fraction=Decimal("1"),
            coupon_amount=Decimal("8"),
            principal_amount=Decimal("0"),
        ),
        CashFlow(
            accrual_start=date(2026, 1, 1),
            accrual_end=date(2027, 1, 1),
            payment_date=date(2027, 1, 1),
            year_fraction=Decimal("1"),
            coupon_amount=Decimal("8"),
            principal_amount=Decimal("100"),
        ),
    ]


def test_semiannual_discount_factor_golden_value():
    """Independent check of a two-year, 8% semiannual discount factor."""
    with localcontext() as context:
        context.prec = 36

        expected = Decimal(1) / (Decimal("1.04") ** 4)

        actual = discount_factor(
            annual_yield=Decimal("0.08"),
            time_years=Decimal("2"),
            compounding_frequency=2,
            precision=36,
        )

        assert abs(actual - expected) < Decimal("1e-30")


def test_bond_price_matches_independent_golden_value():
    """
    Price = 8/(1.04)^2 + 108/(1.04)^4

    Annual coupons: 8
    Principal at maturity: 100
    Yield: 8%, compounded semiannually
    """
    cash_flows = build_golden_cash_flows()

    with localcontext() as context:
        context.prec = 36

        expected = (
            Decimal("8") / (Decimal("1.04") ** 2)
            + Decimal("108") / (Decimal("1.04") ** 4)
        )

        actual = price_cash_flows(
            cash_flows=cash_flows,
            valuation_date=date(2025, 1, 1),
            annual_yield=Decimal("0.08"),
            convention=DayCountConvention.ACT_365F,
            compounding_frequency=2,
            precision=36,
        )

        assert abs(actual - expected) < Decimal("1e-24")


def test_ytm_recovers_original_known_yield():
    """The solver should recover the 8% yield from the golden price."""
    cash_flows = build_golden_cash_flows()

    with localcontext() as context:
        context.prec = 36

        known_price = (
            Decimal("8") / (Decimal("1.04") ** 2)
            + Decimal("108") / (Decimal("1.04") ** 4)
        )

        recovered_yield = yield_to_maturity(
            cash_flows=cash_flows,
            valuation_date=date(2025, 1, 1),
            target_price=known_price,
            convention=DayCountConvention.ACT_365F,
            compounding_frequency=2,
            price_tolerance=Decimal("1e-24"),
            yield_tolerance=Decimal("1e-20"),
            max_iterations=300,
            precision=36,
        )

        assert abs(recovered_yield - Decimal("0.08")) < Decimal("1e-18")
