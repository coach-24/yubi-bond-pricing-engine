import pytest
from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_demand_forecast_endpoint_success():
    response = client.post(
        "/demand-forecast",
        json={
            "baseline_price": "100",
            "baseline_quantity": "1000",
            "proposed_price": "110",
            "price_elasticity": "-1.5",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["classification"] == "elastic"
    assert float(data["baseline_revenue"]) == pytest.approx(100000)
    assert float(data["projected_quantity"]) == pytest.approx(866.784172, rel=1e-6)
    assert float(data["projected_revenue"]) == pytest.approx(95346.2589, rel=1e-6)


def test_demand_forecast_rejects_zero_price():
    response = client.post(
        "/demand-forecast",
        json={
            "baseline_price": "100",
            "baseline_quantity": "1000",
            "proposed_price": "0",
            "price_elasticity": "-1",
        },
    )

    assert response.status_code == 422


def test_demand_forecast_rejects_positive_elasticity():
    response = client.post(
        "/demand-forecast",
        json={
            "baseline_price": "100",
            "baseline_quantity": "1000",
            "proposed_price": "110",
            "price_elasticity": "1.5",
        },
    )

    assert response.status_code == 422


def test_demand_forecast_rejects_negative_quantity():
    response = client.post(
        "/demand-forecast",
        json={
            "baseline_price": "100",
            "baseline_quantity": "-100",
            "proposed_price": "110",
            "price_elasticity": "-1",
        },
    )

    assert response.status_code == 422


def test_demand_forecast_rejects_unexpected_fields():
    response = client.post(
        "/demand-forecast",
        json={
            "baseline_price": "100",
            "baseline_quantity": "1000",
            "proposed_price": "110",
            "price_elasticity": "-1",
            "unexpected_field": "invalid",
        },
    )

    assert response.status_code == 422
