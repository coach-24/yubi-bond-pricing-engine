from datetime import UTC, datetime

from fastapi.testclient import TestClient

from src.api.main import app
from src.market_data.models import MarketQuote
from src.market_data.store import market_data_store

client = TestClient(app)


def valid_request():
    return {
        "bond": {
            "bond_id": "BOND-001",
            "face_value": "1000",
            "annual_coupon_rate": "0.08",
            "issue_date": "2023-01-01",
            "maturity_date": "2025-01-01",
            "coupon_frequency": 1,
            "day_count_convention": "ACT/365F",
        },
        "market": {
            "valuation_date": "2024-01-01",
            "annual_yield": "0.07",
            "compounding_frequency": 2,
        },
    }


def test_pricing_api_returns_bond_price():
    response = client.post("/price", json=valid_request())

    assert response.status_code == 200

    data = response.json()

    assert data["bond_id"] == "BOND-001"
    assert data["currency"] == "INR"
    assert float(data["dirty_price"]) > 0
    assert len(data["cash_flows"]) == 1
    assert float(data["dirty_price"]) > 0
    assert float(data["clean_price"]) > 0
    assert float(data["accrued_interest"]) == 0
    assert float(data["macaulay_duration"]) > 0
    assert float(data["modified_duration"]) > 0
    assert float(data["convexity"]) > 0
    assert float(data["yield_to_maturity"]) > -1
    assert float(data["modified_duration"]) < float(data["macaulay_duration"])


def test_pricing_api_rejects_valuation_before_issue():
    request = valid_request()
    request["market"]["valuation_date"] = "2022-01-01"

    response = client.post("/price", json=request)

    assert response.status_code == 422


def test_pricing_api_rejects_invalid_yield():
    request = valid_request()
    request["market"]["annual_yield"] = "-2"

    response = client.post("/price", json=request)

    assert response.status_code == 422


def test_pricing_uses_market_mid_yield():
    bond_id = "BOND-001"
    market_data_store.delete(bond_id)

    quote = MarketQuote(
        bond_id=bond_id,
        valuation_date="2024-01-01",
        observed_at=datetime.now(UTC),
        bid_yield="0.069",
        ask_yield="0.071",
        source="test-provider",
    )

    market_data_store.upsert(quote)

    payload = {
        "bond": {
            "bond_id": bond_id,
            "face_value": "1000",
            "annual_coupon_rate": "0.08",
            "issue_date": "2023-01-01",
            "maturity_date": "2025-01-01",
            "coupon_frequency": 1,
            "day_count_convention": "ACT/365F",
        },
        "market": {
            "valuation_date": "2024-01-01",
            "annual_yield": "0.10",
            "compounding_frequency": 2,
        },
    }

    response = client.post("/price", json=payload)

    assert response.status_code == 200
    assert response.json()["annual_yield"] == "0.070"

    market_data_store.delete(bond_id)
