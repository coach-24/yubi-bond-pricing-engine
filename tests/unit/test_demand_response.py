from decimal import Decimal

import pytest

from src.elasticity.demand_response import forecast_bond_demand


def test_price_increase_reduces_demand():
    result = forecast_bond_demand(
        baseline_price=Decimal(100),
        baseline_quantity=Decimal(1000),
        proposed_price=Decimal(110),
        price_elasticity=Decimal("-1.5"),
    )

    assert result.projected_quantity < Decimal(1000)
    assert result.projected_revenue < result.baseline_revenue
    assert result.classification == "elastic"


def test_price_decrease_increases_demand():
    result = forecast_bond_demand(
        baseline_price=Decimal(100),
        baseline_quantity=Decimal(1000),
        proposed_price=Decimal(90),
        price_elasticity=Decimal(-1),
    )

    assert result.projected_quantity > Decimal(1000)
    assert result.classification == "unit_elastic"


def test_zero_elasticity_keeps_quantity_constant():
    result = forecast_bond_demand(
        baseline_price=Decimal(100),
        baseline_quantity=Decimal(1000),
        proposed_price=Decimal(120),
        price_elasticity=Decimal(0),
    )

    assert result.projected_quantity == Decimal(1000)
    assert result.classification == "inelastic"


def test_unit_elasticity_keeps_revenue_constant():
    result = forecast_bond_demand(
        baseline_price=Decimal(100),
        baseline_quantity=Decimal(1000),
        proposed_price=Decimal(125),
        price_elasticity=Decimal(-1),
    )

    assert abs(result.projected_revenue - result.baseline_revenue) < Decimal("1e-20")


def test_invalid_positive_elasticity_rejected():
    with pytest.raises(ValueError, match="zero or negative"):
        forecast_bond_demand(
            Decimal(100),
            Decimal(1000),
            Decimal(110),
            Decimal("0.5"),
        )


def test_zero_baseline_quantity_rejected():
    with pytest.raises(ValueError, match="positive"):
        forecast_bond_demand(
            Decimal(100),
            Decimal(0),
            Decimal(110),
            Decimal(-1),
        )


def test_invalid_precision_rejected():
    with pytest.raises(ValueError, match="at least 16"):
        forecast_bond_demand(
            Decimal(100),
            Decimal(1000),
            Decimal(110),
            Decimal(-1),
            precision=10,
        )
