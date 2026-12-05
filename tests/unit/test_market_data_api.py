from fastapi.testclient import TestClient

from src.api.main import app
from src.market_data.store import market_data_store

client = TestClient(app)


def setup_function():
    market_data_store.delete("API-BOND-001")


def test_publish_market_quote():
    response = client.post(
        "/market-data",
        json={
            "bond_id": "API-BOND-001",
            "valuation_date": "2024-01-01",
            "observed_at": "2024-01-01T10:00:00Z",
            "bid_yield": "0.069",
            "ask_yield": "0.071",
            "source": "test-provider",
        },
    )

    assert response.status_code == 200
    assert response.json()["bond_id"] == "API-BOND-001"
    assert response.json()["mid_yield"] == "0.070"


def test_get_market_quote():
    client.post(
        "/market-data",
        json={
            "bond_id": "API-BOND-001",
            "valuation_date": "2024-01-01",
            "observed_at": "2024-01-01T10:00:00Z",
            "bid_yield": "0.069",
            "ask_yield": "0.071",
            "source": "test-provider",
        },
    )

    response = client.get("/market-data/API-BOND-001")

    assert response.status_code == 200
    assert response.json()["ask_yield"] == "0.071"


def test_get_missing_market_quote():
    response = client.get("/market-data/UNKNOWN-BOND")

    assert response.status_code == 404


def test_reject_older_market_quote():
    payload = {
        "bond_id": "API-BOND-001",
        "valuation_date": "2024-01-01",
        "observed_at": "2024-01-01T09:00:00Z",
        "bid_yield": "0.069",
        "ask_yield": "0.071",
        "source": "test-provider",
    }

    client.post(
        "/market-data",
        json={
            **payload,
            "observed_at": "2024-01-01T11:00:00Z",
        },
    )

    response = client.post("/market-data", json=payload)

    assert response.status_code == 409
