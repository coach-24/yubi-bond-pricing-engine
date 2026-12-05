from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext


@dataclass(frozen=True)
class ElasticityResult:
    elasticity: Decimal
    classification: str
    price_change_percent: Decimal
    quantity_change_percent: Decimal


def _decimal(value: Decimal | str | int) -> Decimal:
    if isinstance(value, bool):
        raise TypeError("Boolean values are not valid numeric inputs.")

    try:
        result = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Input must be a valid decimal number.")

    if not result.is_finite():
        raise ValueError("Input must be finite.")

    return result


def calculate_price_elasticity(
    original_price: Decimal | str | int,
    new_price: Decimal | str | int,
    original_quantity: Decimal | str | int,
    new_quantity: Decimal | str | int,
    precision: int = 28,
) -> ElasticityResult:
    """
    Calculate price elasticity using the midpoint (arc) method.
    """

    p1 = _decimal(original_price)
    p2 = _decimal(new_price)
    q1 = _decimal(original_quantity)
    q2 = _decimal(new_quantity)

    if p1 <= 0 or p2 <= 0:
        raise ValueError("Prices must be positive.")

    if q1 < 0 or q2 < 0:
        raise ValueError("Demand quantities cannot be negative.")

    if p1 + p2 == 0 or q1 + q2 == 0:
        raise ValueError("Midpoint denominator cannot be zero.")

    if p1 == p2:
        raise ValueError("Elasticity is undefined when price does not change.")

    if precision < 16:
        raise ValueError("Precision must be at least 16.")

    with localcontext() as ctx:
        ctx.prec = precision

        average_price = (p1 + p2) / Decimal(2)
        average_quantity = (q1 + q2) / Decimal(2)

        price_change = (p2 - p1) / average_price
        quantity_change = (q2 - q1) / average_quantity

        elasticity = quantity_change / price_change

        absolute_elasticity = abs(elasticity)

        if absolute_elasticity > 1:
            classification = "elastic"
        elif absolute_elasticity == 1:
            classification = "unit_elastic"
        else:
            classification = "inelastic"

        return ElasticityResult(
            elasticity=+elasticity,
            classification=classification,
            price_change_percent=+(price_change * 100),
            quantity_change_percent=+(quantity_change * 100),
        )
