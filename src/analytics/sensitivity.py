
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext

from src.cashflows.scheduler import CashFlow
from src.conventions.day_count import DayCountConvention
from src.pricing.discounting import price_cash_flows

BASIS_POINT = Decimal("0.0001")


@dataclass(frozen=True)
class StressScenario:
    shock_bps: int
    stressed_yield: Decimal
    stressed_price: Decimal
    price_change: Decimal
    percentage_change: Decimal


@dataclass(frozen=True)
class SensitivityMetrics:
    dv01: Decimal
    stress_scenarios: tuple[StressScenario, ...]


def calculate_sensitivity(
    cash_flows: Sequence[CashFlow],
    valuation_date: date,
    annual_yield: Decimal,
    convention: DayCountConvention,
    compounding_frequency: int = 2,
    precision: int = 28,
    precomputed_base_price: Decimal | None = None,
) -> SensitivityMetrics:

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

    if annual_yield <= -Decimal(compounding_frequency):
        raise ValueError("Yield is outside the valid compounding domain.")

    if precomputed_base_price is not None:
        if not isinstance(precomputed_base_price, Decimal):
            raise TypeError("Precomputed base price must be a Decimal.")

        if (
            not precomputed_base_price.is_finite()
            or precomputed_base_price <= 0
        ):
            raise ValueError(
                "Precomputed base price must be finite and positive."
            )

    with localcontext() as context:
        context.prec = precision

        if precomputed_base_price is None:
            base_price = price_cash_flows(
                cash_flows,
                valuation_date,
                annual_yield,
                convention,
                compounding_frequency,
                precision,
            )
        else:
            base_price = precomputed_base_price

        if not base_price.is_finite() or base_price <= 0:
            raise ValueError("Base price must be finite and positive.")

        lower_yield = annual_yield - BASIS_POINT
        upper_yield = annual_yield + BASIS_POINT

        lower_price = price_cash_flows(
            cash_flows,
            valuation_date,
            lower_yield,
            convention,
            compounding_frequency,
            precision,
        )

        upper_price = price_cash_flows(
            cash_flows,
            valuation_date,
            upper_yield,
            convention,
            compounding_frequency,
            precision,
        )

        # Central-difference DV01: estimated price change per 1 bp.
        dv01 = (lower_price - upper_price) / Decimal(2)

        scenarios = []

        for shock in (-50, 50, 100):
            shock_amount = Decimal(shock) * BASIS_POINT
            stressed_yield = annual_yield + shock_amount

            if stressed_yield <= -Decimal(compounding_frequency):
                raise ValueError(
                    f"Yield shock of {shock} bps is outside the valid domain."
                )

            stressed_price = price_cash_flows(
                cash_flows,
                valuation_date,
                stressed_yield,
                convention,
                compounding_frequency,
                precision,
            )

            price_change = stressed_price - base_price
            percentage_change = (price_change / base_price) * Decimal(100)

            scenarios.append(
                StressScenario(
                    shock_bps=shock,
                    stressed_yield=stressed_yield,
                    stressed_price=stressed_price,
                    price_change=price_change,
                    percentage_change=percentage_change,
                )
            )

        return SensitivityMetrics(
            dv01=dv01,
            stress_scenarios=tuple(scenarios),
        )
