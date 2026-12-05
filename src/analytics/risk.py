
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext

from src.cashflows.scheduler import CashFlow
from src.conventions.day_count import DayCountConvention
from src.pricing.discounting import (
    cash_flow_time,
    discount_factor,
    price_cash_flows,
)


@dataclass(frozen=True)
class BondRiskMetrics:
    macaulay_duration: Decimal
    modified_duration: Decimal
    convexity: Decimal
    dirty_price: Decimal


def calculate_risk_metrics(
    cash_flows: Sequence[CashFlow],
    valuation_date: date,
    annual_yield: Decimal,
    convention: DayCountConvention,
    compounding_frequency: int = 2,
    precision: int = 28,
    precomputed_dirty_price: Decimal | None = None,
) -> BondRiskMetrics:
    """
    Calculate Macaulay duration, modified duration and convexity.

    Assumes non-negative future cash flows and periodic compounding.
    Duration is expressed in years.

    Reuses a precomputed dirty price when provided.
    """

    if not cash_flows:
        raise ValueError("At least one cash flow is required.")

    if isinstance(compounding_frequency, bool) or not isinstance(
        compounding_frequency, int
    ):
        raise TypeError("Compounding frequency must be an integer.")

    if compounding_frequency <= 0:
        raise ValueError("Compounding frequency must be positive.")

    if isinstance(precision, bool) or not isinstance(precision, int):
        raise TypeError("Precision must be an integer.")

    if precision < 16:
        raise ValueError("Precision must be at least 16.")

    for cash_flow in cash_flows:
        if cash_flow.payment_date < valuation_date:
            raise ValueError("Past cash flows are not supported.")

        if cash_flow.total_amount < 0:
            raise ValueError("Negative cash flows are not supported.")

    if not any(
        cf.payment_date > valuation_date and cf.total_amount > 0
        for cf in cash_flows
    ):
        raise ValueError("At least one positive future cash flow is required.")

    if precomputed_dirty_price is not None:
        if not isinstance(precomputed_dirty_price, Decimal):
            raise TypeError("Precomputed dirty price must be a Decimal.")

        if (
            not precomputed_dirty_price.is_finite()
            or precomputed_dirty_price <= 0
        ):
            raise ValueError(
                "Precomputed dirty price must be finite and positive."
            )

    with localcontext() as context:
        context.prec = precision

        frequency = Decimal(compounding_frequency)
        base = Decimal(1) + annual_yield / frequency

        if base <= 0:
            raise ValueError(
                "Yield must be greater than negative compounding frequency."
            )

        if precomputed_dirty_price is None:
            dirty_price = price_cash_flows(
                cash_flows=cash_flows,
                valuation_date=valuation_date,
                annual_yield=annual_yield,
                convention=convention,
                compounding_frequency=compounding_frequency,
                precision=precision,
            )
        else:
            dirty_price = precomputed_dirty_price

        if not dirty_price.is_finite() or dirty_price <= 0:
            raise ValueError("Bond price must be finite and positive.")

        weighted_time = Decimal(0)
        weighted_convexity = Decimal(0)

        for cash_flow in cash_flows:
            if cash_flow.total_amount == 0:
                continue

            time_years = cash_flow_time(
                cash_flows,
                valuation_date,
                cash_flow.payment_date,
                convention,
            )

            df = discount_factor(
                annual_yield=annual_yield,
                time_years=time_years,
                compounding_frequency=compounding_frequency,
                precision=precision,
            )

            present_value = cash_flow.total_amount * df

            weighted_time += present_value * time_years

            weighted_convexity += (
                present_value
                * time_years
                * (time_years + Decimal(1) / frequency)
                / (base * base)
            )

        macaulay = weighted_time / dirty_price
        modified = macaulay / base
        convexity = weighted_convexity / dirty_price

        return BondRiskMetrics(
            macaulay_duration=macaulay,
            modified_duration=modified,
            convexity=convexity,
            dirty_price=dirty_price,
        )
