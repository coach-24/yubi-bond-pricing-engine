from decimal import Decimal

import pytest

from src.elasticity.model import calculate_price_elasticity


def test_elastic_demand():
    result = calculate_price_elasticity("100", "102", "1000", "960")

    assert result.classification == "elastic"
    assert result.elasticity < 0


def test_inelastic_demand():
    result = calculate_price_elasticity("100", "110", "1000", "980")

    assert result.classification == "inelastic"


def test_unit_elastic_demand():
    result = calculate_price_elasticity("90", "110", "110", "90")

    assert result.classification == "unit_elastic"
    assert result.elasticity == Decimal(-1)


def test_perfectly_inelastic_demand():
    result = calculate_price_elasticity("100", "110", "100", "100")

    assert result.elasticity == Decimal(0)
    assert result.classification == "inelastic"


def test_zero_price_change_is_rejected():
    with pytest.raises(ValueError):
        calculate_price_elasticity("100", "100", "100", "90")


def test_negative_price_is_rejected():
    with pytest.raises(ValueError):
        calculate_price_elasticity("-100", "110", "100", "90")


def test_negative_quantity_is_rejected():
    with pytest.raises(ValueError):
        calculate_price_elasticity("100", "110", "100", "-10")


def test_zero_demand_at_both_observations_is_rejected():
    with pytest.raises(ValueError):
        calculate_price_elasticity("100", "110", "0", "0")


def test_invalid_precision_is_rejected():
    with pytest.raises(ValueError):
        calculate_price_elasticity("100", "110", "100", "90", precision=10)
