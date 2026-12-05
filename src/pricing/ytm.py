from collections.abc import Sequence
from datetime import date
from decimal import Decimal, localcontext

from src.cashflows.scheduler import CashFlow
from src.conventions.day_count import DayCountConvention
from src.pricing.discounting import price_cash_flows


def yield_to_maturity(
    cash_flows: Sequence[CashFlow],
    valuation_date: date,
    target_price: Decimal,
    convention: DayCountConvention,
    compounding_frequency: int = 2,
    price_tolerance: Decimal = Decimal("0.00000001"),
    yield_tolerance: Decimal = Decimal("0.000000000001"),
    max_iterations: int = 200,
    precision: int = 28,
) -> Decimal:
    """
    Calculate annual nominal yield to maturity using bisection.

    Assumptions:
    - All cash flows are strictly positive.
    - Cash flows occur on or after the valuation date.
    - Yield uses periodic compounding.
    - target_price is the dirty price.
    """
    if not cash_flows:
        raise ValueError("At least one cash flow is required.")

    if target_price <= 0:
        raise ValueError("Target price must be positive.")

    if isinstance(compounding_frequency, bool) or not isinstance(
        compounding_frequency, int
    ):
        raise TypeError("Compounding frequency must be an integer.")

    if compounding_frequency <= 0:
        raise ValueError("Compounding frequency must be positive.")

    if price_tolerance <= 0 or yield_tolerance <= 0:
        raise ValueError("Tolerances must be positive.")

    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int):
        raise TypeError("Maximum iterations must be an integer.")

    if max_iterations <= 0:
        raise ValueError("Maximum iterations must be positive.")

    if precision < 16:
        raise ValueError("Precision must be at least 16 decimal places.")

    for cash_flow in cash_flows:
        if cash_flow.payment_date < valuation_date:
            raise ValueError("Cash flows before valuation date are not supported.")

        if cash_flow.total_amount < 0:
            raise ValueError("YTM solver requires strictly positive cash flows.")
    if not any(
        cash_flow.payment_date > valuation_date and cash_flow.total_amount > 0
        for cash_flow in cash_flows
    ):
        raise ValueError("At least one future cash flow is required.")
    with localcontext() as context:
        context.prec = precision

        frequency = Decimal(compounding_frequency)

        def calculate_price(rate: Decimal) -> Decimal:
            return price_cash_flows(
                cash_flows=cash_flows,
                valuation_date=valuation_date,
                annual_yield=rate,
                convention=convention,
                compounding_frequency=compounding_frequency,
                precision=precision,
            )

        # The lower boundary must remain strictly above -frequency.
        low = -frequency + Decimal("1e-12")
        high = Decimal("0.10")

        low_price = calculate_price(low)

        if low_price < target_price:
            raise ValueError("Target price is outside the supported yield range.")

        # Expand the upper bound until its price is below the target.
        high_price = calculate_price(high)

        for _ in range(100):
            if high_price <= target_price:
                break

            high = high * 2 + Decimal("0.10")
            high_price = calculate_price(high)
        else:
            raise ValueError("Unable to establish an upper yield bound.")

        if high_price > target_price:
            raise ValueError("Unable to bracket the YTM solution.")

        # Bisection: bond price decreases as yield increases
        # for strictly positive future cash flows.
        for _ in range(max_iterations):
            midpoint = (low + high) / Decimal(2)
            midpoint_price = calculate_price(midpoint)

            price_error = abs(midpoint_price - target_price)

            if price_error <= price_tolerance:
                return midpoint

            if high - low <= yield_tolerance:
                return midpoint

            if midpoint_price > target_price:
                low = midpoint
            else:
                high = midpoint

        raise ArithmeticError("YTM solver did not converge within the iteration limit.")
