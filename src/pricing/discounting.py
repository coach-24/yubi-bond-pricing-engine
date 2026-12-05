from calendar import monthrange
from collections.abc import Sequence
from datetime import date
from decimal import Decimal, localcontext

from src.cashflows.scheduler import CashFlow
from src.conventions.day_count import (
    DayCountConvention,
    ReferencePeriod,
    year_fraction,
)


def _icma_discount_time(
    cash_flows: Sequence[CashFlow],
    start_date: date,
    end_date: date,
) -> Decimal:
    """Calculate ICMA discount time using the bond's quasi-coupon periods."""

    reference_period_map = {
        (period.start, period.end): period
        for cash_flow in cash_flows
        for period in cash_flow.reference_periods
    }

    reference_periods = sorted(
        reference_period_map.values(),
        key=lambda period: period.start,
    )
    if not reference_periods:
        raise ValueError("ICMA discounting requires reference-period metadata.")

    frequencies = {
        cash_flow.coupon_frequency
        for cash_flow in cash_flows
        if cash_flow.coupon_frequency is not None
    }

    if len(frequencies) != 1 or any(
        cash_flow.coupon_frequency is None for cash_flow in cash_flows
    ):
        raise ValueError("ICMA cash flows must have a consistent coupon frequency.")

    if any(not cash_flow.reference_periods for cash_flow in cash_flows):
        raise ValueError("Every ICMA cash flow must include reference-period metadata.")

    frequency = frequencies.pop()

    if frequency not in {1, 2, 4, 12}:
        raise ValueError("Unsupported ICMA coupon frequency.")

    for cash_flow in cash_flows:
        expected_fraction = year_fraction(
            cash_flow.accrual_start,
            cash_flow.accrual_end,
            DayCountConvention.ACT_ACT_ICMA,
            reference_periods=cash_flow.reference_periods,
            frequency=frequency,
        )
        if expected_fraction != cash_flow.year_fraction:
            raise ValueError(
                "ICMA cash-flow year fraction does not match its reference periods."
            )

    months = 12 // frequency

    # A caller may pass only future cash flows, so the valuation date can
    # precede the first metadata period. Extend backward from the original
    # schedule boundary, retaining its day and end-of-month convention.
    while start_date < reference_periods[0].start:
        current = reference_periods[0].start
        month_index = current.year * 12 + current.month - 1 - months
        previous_year, previous_month_zero = divmod(month_index, 12)
        previous_month = previous_month_zero + 1
        previous_last_day = monthrange(previous_year, previous_month)[1]
        current_is_eom = current.day == monthrange(current.year, current.month)[1]
        previous_day = (
            previous_last_day if current_is_eom else min(current.day, previous_last_day)
        )
        previous_start = date(previous_year, previous_month, previous_day)
        reference_periods.insert(0, ReferencePeriod(previous_start, current))

    # Extend the final quasi-coupon period if payment occurs later.
    while end_date > reference_periods[-1].end:
        previous_end = reference_periods[-1].end
        next_month_index = previous_end.year * 12 + previous_end.month - 1 + months
        next_year, next_month_zero = divmod(next_month_index, 12)
        next_month = next_month_zero + 1

        next_day = (
            monthrange(next_year, next_month)[1]
            if previous_end.day == monthrange(previous_end.year, previous_end.month)[1]
            else min(
                previous_end.day,
                monthrange(next_year, next_month)[1],
            )
        )

        next_end = date(next_year, next_month, next_day)

        reference_periods.append(ReferencePeriod(previous_end, next_end))

    return year_fraction(
        start_date,
        end_date,
        DayCountConvention.ACT_ACT_ICMA,
        reference_periods=tuple(reference_periods),
        frequency=frequency,
    )


def cash_flow_time(
    cash_flows: Sequence[CashFlow],
    valuation_date: date,
    payment_date: date,
    convention: DayCountConvention,
) -> Decimal:
    """Return the year fraction used to discount a cash flow."""
    if convention == DayCountConvention.ACT_ACT_ICMA:
        return _icma_discount_time(cash_flows, valuation_date, payment_date)
    return year_fraction(valuation_date, payment_date, convention)


def discount_factor(
    annual_yield: Decimal,
    time_years: Decimal,
    compounding_frequency: int = 2,
    precision: int = 28,
) -> Decimal:
    """
    Calculate the discount factor using nominal annual yield
    with periodic compounding.

    Example:
        8% annual yield = Decimal("0.08")
        Semiannual compounding = 2
    """
    if time_years < 0:
        raise ValueError("Time to payment cannot be negative.")

    if isinstance(compounding_frequency, bool) or not isinstance(
        compounding_frequency, int
    ):
        raise TypeError("Compounding frequency must be an integer.")

    if compounding_frequency <= 0:
        raise ValueError("Compounding frequency must be positive.")

    if annual_yield <= Decimal(-compounding_frequency):
        raise ValueError("Yield must be greater than negative compounding frequency.")

    if precision < 16:
        raise ValueError("Precision must be at least 16 decimal places.")

    if time_years == 0:
        return Decimal(1)

    with localcontext() as context:
        context.prec = precision

        frequency = Decimal(compounding_frequency)
        base = Decimal(1) + annual_yield / frequency
        exponent = -frequency * time_years

        return base**exponent


def present_value(
    cash_flow_amount: Decimal,
    annual_yield: Decimal,
    time_years: Decimal,
    compounding_frequency: int = 2,
    precision: int = 28,
) -> Decimal:
    """Calculate the present value of a single future cash flow."""
    factor = discount_factor(
        annual_yield=annual_yield,
        time_years=time_years,
        compounding_frequency=compounding_frequency,
        precision=precision,
    )

    with localcontext() as context:
        context.prec = precision
        return cash_flow_amount * factor


def price_cash_flows(
    cash_flows: Sequence[CashFlow],
    valuation_date: date,
    annual_yield: Decimal,
    convention: DayCountConvention,
    compounding_frequency: int = 2,
    precision: int = 28,
) -> Decimal:
    """
    Calculate the dirty price of a bond by discounting
    every future cash flow to the valuation date.

    Cash flows on the valuation date are included without discounting.
    Cash flows before the valuation date are rejected.
    """
    if precision < 16:
        raise ValueError("Precision must be at least 16 decimal places.")

    if not cash_flows:
        raise ValueError("At least one cash flow is required.")

    # Validate the yield and compounding inputs even before iteration.
    if isinstance(compounding_frequency, bool) or not isinstance(
        compounding_frequency, int
    ):
        raise TypeError("Compounding frequency must be an integer.")

    if compounding_frequency <= 0:
        raise ValueError("Compounding frequency must be positive.")

    if annual_yield <= Decimal(-compounding_frequency):
        raise ValueError("Yield must be greater than negative compounding frequency.")

    total_present_value = Decimal(0)

    with localcontext() as context:
        context.prec = precision

        for cash_flow in cash_flows:
            if cash_flow.payment_date < valuation_date:
                raise ValueError(
                    "Cannot price a cash flow dated before the valuation date."
                )

            time_years = cash_flow_time(
                cash_flows,
                valuation_date,
                cash_flow.payment_date,
                convention,
            )
            factor = discount_factor(
                annual_yield=annual_yield,
                time_years=time_years,
                compounding_frequency=compounding_frequency,
                precision=precision,
            )

            total_present_value += cash_flow.total_amount * factor

        return total_present_value
