from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_elasticity_api_returns_result():
    response = client.post(
        "/elasticity",
        json={
            "original_price": "90",
            "new_price": "110",
            "original_quantity": "110",
            "new_quantity": "90",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["classification"] == "unit_elastic"
    assert float(data["elasticity"]) == -1.0


def test_elasticity_api_rejects_equal_prices():
    response = client.post(
        "/elasticity",
        json={
            "original_price": "100",
            "new_price": "100",
            "original_quantity": "100",
            "new_quantity": "90",
        },
    )

    assert response.status_code == 422


def test_elasticity_api_rejects_negative_price():
    response = client.post(
        "/elasticity",
        json={
            "original_price": "-100",
            "new_price": "110",
            "original_quantity": "100",
            "new_quantity": "90",
        },
    )

    assert response.status_code == 422


def test_elasticity_api_rejects_missing_fields():
    response = client.post(
        "/elasticity",
        json={
            "original_price": "100",
        },
    )

    assert response.status_code == 422
