from decimal import Decimal


def calculate_clean_price(
    dirty_price: Decimal,
    accrued_interest: Decimal,
) -> Decimal:
    """
    Calculate clean bond price.

    Clean price = Dirty price - Accrued interest.
    """

    if dirty_price <= 0:
        raise ValueError("Dirty price must be positive.")

    if accrued_interest < 0:
        raise ValueError("Accrued interest cannot be negative.")

    return dirty_price - accrued_interest
