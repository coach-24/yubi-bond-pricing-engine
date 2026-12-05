from decimal import Decimal

import pytest

from src.elasticity.demand_response import forecast_bond_demand


def forecast(price, quantity, proposed_price, elasticity, precision=28):
    return forecast_bond_demand(
        baseline_price=Decimal(price),
        baseline_quantity=Decimal(quantity),
        proposed_price=Decimal(proposed_price),
        price_elasticity=Decimal(elasticity),
        precision=precision,
    )


@pytest.mark.parametrize(
    ("elasticity", "expected_revenue_direction"),
    [
        ("-0.5", "increase"),
        ("-1", "same"),
        ("-1.5", "decrease"),
    ],
)
def test_revenue_behavior_matches_elasticity(elasticity, expected_revenue_direction):
    result = forecast("100", "1000", "110", elasticity)

    if expected_revenue_direction == "increase":
        assert result.projected_revenue > result.baseline_revenue
    elif expected_revenue_direction == "decrease":
        assert result.projected_revenue < result.baseline_revenue
    else:
        assert abs(result.projected_revenue - result.baseline_revenue) < Decimal(
            "1e-20"
        )


def test_extremely_large_price_increase_remains_finite():
    result = forecast("100", "1000", "1000000", "-2")

    assert result.projected_quantity.is_finite()
    assert result.projected_revenue.is_finite()
    assert result.projected_quantity > 0
    assert result.projected_revenue > 0


def test_extremely_small_prices_remain_finite():
    result = forecast("1E-20", "1E20", "2E-20", "-1.5")

    assert result.projected_quantity.is_finite()
    assert result.projected_revenue.is_finite()
    assert result.projected_quantity > 0
    assert result.projected_revenue > 0


def test_high_elasticity_produces_strong_demand_response():
    result = forecast("100", "1000", "101", "-10")

    assert result.projected_quantity < Decimal(1000)
    assert result.projected_revenue < result.baseline_revenue


def test_quantity_scaling_preserves_percentage_changes():
    original = forecast("100", "1000", "110", "-1.5")
    scaled = forecast("100", "2000", "110", "-1.5")

    assert scaled.projected_quantity == original.projected_quantity * 2
    assert scaled.projected_revenue == original.projected_revenue * 2
    assert abs(
        scaled.quantity_change_percent - original.quantity_change_percent
    ) < Decimal("1e-24")


@pytest.mark.parametrize(
    ("price", "quantity", "proposed_price", "elasticity"),
    [
        ("0", "1000", "110", "-1"),
        ("100", "1000", "0", "-1"),
        ("-100", "1000", "110", "-1"),
        ("100", "-1000", "110", "-1"),
        ("100", "1000", "-110", "-1"),
    ],
)
def test_invalid_market_inputs_are_rejected(
    price, quantity, proposed_price, elasticity
):
    with pytest.raises(ValueError):
        forecast(price, quantity, proposed_price, elasticity)


@pytest.mark.parametrize("invalid_value", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_price_is_rejected(invalid_value):
    with pytest.raises(ValueError):
        forecast(invalid_value, "1000", "110", "-1")


def test_non_decimal_input_is_rejected():
    with pytest.raises(ValueError):
        forecast_bond_demand(
            baseline_price=100.0,
            baseline_quantity=Decimal(1000),
            proposed_price=Decimal(110),
            price_elasticity=Decimal(-1),
        )


def test_higher_precision_retains_more_decimal_digits():
    low_precision = forecast("100", "1000", "110", "-1.5", precision=16)
    high_precision = forecast("100", "1000", "110", "-1.5", precision=50)

    assert high_precision.projected_quantity.is_finite()
    assert len(high_precision.projected_quantity.as_tuple().digits) >= (
        len(low_precision.projected_quantity.as_tuple().digits)
    )
