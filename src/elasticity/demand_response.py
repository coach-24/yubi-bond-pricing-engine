from dataclasses import dataclass
from decimal import Decimal, localcontext


@dataclass(frozen=True)
class DemandForecast:
    baseline_revenue: Decimal
    projected_quantity: Decimal
    projected_revenue: Decimal
    quantity_change_percent: Decimal
    revenue_change_percent: Decimal
    elasticity: Decimal
    classification: str


def forecast_bond_demand(
    baseline_price: Decimal,
    baseline_quantity: Decimal,
    proposed_price: Decimal,
    price_elasticity: Decimal,
    precision: int = 28,
) -> DemandForecast:
    """
    Estimate demand using a constant-elasticity demand model.

    Q2 = Q1 * (P2 / P1) ** elasticity

    The model assumes a constant price elasticity over the
    proposed price range. It is a scenario estimate, not a
    market-demand prediction.
    """
    values = (
        baseline_price,
        baseline_quantity,
        proposed_price,
        price_elasticity,
    )

    if any(not isinstance(value, Decimal) for value in values):
        raise ValueError("All inputs must be Decimal values.")

    if any(not value.is_finite() for value in values):
        raise ValueError("All inputs must be finite.")

    if baseline_price <= 0 or proposed_price <= 0:
        raise ValueError("Prices must be positive.")

    if baseline_quantity <= 0:
        raise ValueError("Baseline quantity must be positive.")

    if price_elasticity > 0:
        raise ValueError("Price elasticity must be zero or negative.")

    if not isinstance(precision, int) or isinstance(precision, bool) or precision < 16:
        raise ValueError("Precision must be an integer of at least 16.")

    with localcontext() as ctx:
        ctx.prec = precision

        price_ratio = proposed_price / baseline_price

        projected_quantity = baseline_quantity * (price_ratio**price_elasticity)

        baseline_revenue = baseline_price * baseline_quantity
        projected_revenue = proposed_price * projected_quantity

        quantity_change_percent = (
            (projected_quantity - baseline_quantity) / baseline_quantity * Decimal(100)
        )

        revenue_change_percent = (
            (projected_revenue - baseline_revenue) / baseline_revenue * Decimal(100)
        )

        absolute_elasticity = abs(price_elasticity)

        if absolute_elasticity > 1:
            classification = "elastic"
        elif absolute_elasticity == 1:
            classification = "unit_elastic"
        else:
            classification = "inelastic"

        return DemandForecast(
            baseline_revenue=+baseline_revenue,
            projected_quantity=+projected_quantity,
            projected_revenue=+projected_revenue,
            quantity_change_percent=+quantity_change_percent,
            revenue_change_percent=+revenue_change_percent,
            elasticity=+price_elasticity,
            classification=classification,
        )
