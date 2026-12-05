from collections.abc import Sequence
from datetime import date
from decimal import Decimal, localcontext

from src.cashflows.scheduler import CashFlow
from src.conventions.day_count import DayCountConvention, year_fraction


def calculate_accrued_interest(
    cash_flows: Sequence[CashFlow],
    settlement_date: date,
    convention: DayCountConvention,
    precision: int = 28,
) -> Decimal:
    """
    Calculate accrued coupon interest at settlement.

    Accrued interest is zero on coupon dates under the
    post-coupon settlement convention.
    """

    if not cash_flows:
        raise ValueError("At least one cash flow is required.")

    if precision < 16:
        raise ValueError("Precision must be at least 16.")

    first_date = cash_flows[0].accrual_start
    final_date = cash_flows[-1].accrual_end

    if settlement_date < first_date or settlement_date >= final_date:
        raise ValueError("Settlement date must be within the bond's accrual schedule.")

    with localcontext() as context:
        context.prec = precision

        for cash_flow in cash_flows:
            if cash_flow.accrual_start <= settlement_date < cash_flow.accrual_end:
                full_period_fraction = cash_flow.year_fraction

                if full_period_fraction <= 0:
                    raise ValueError("Cash-flow accrual period must be positive.")

                if convention == DayCountConvention.ACT_ACT_ICMA:
                    if (
                        not cash_flow.reference_periods
                        or cash_flow.coupon_frequency is None
                    ):
                        raise ValueError(
                            "ICMA cash flow is missing reference-period metadata."
                        )

                    elapsed_fraction = year_fraction(
                        cash_flow.accrual_start,
                        settlement_date,
                        convention,
                        reference_periods=cash_flow.reference_periods,
                        frequency=cash_flow.coupon_frequency,
                    )
                else:
                    elapsed_fraction = year_fraction(
                        cash_flow.accrual_start,
                        settlement_date,
                        convention,
                    )

                return cash_flow.coupon_amount * elapsed_fraction / full_period_fraction

        # Settlement on a coupon date: accrued interest resets to zero.
        return Decimal(0)
