from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.market_data.models import MarketQuote
from src.market_data.store import MarketDataStore


def make_quote(
    observed_at=None,
    bid="0.069",
    ask="0.071",
):
    return MarketQuote(
        bond_id="BOND-001",
        valuation_date=date(2024, 1, 1),
        observed_at=observed_at or datetime(2024, 1, 1, 10, 0, tzinfo=UTC),
        bid_yield=Decimal(bid),
        ask_yield=Decimal(ask),
        source="test-provider",
    )


def test_mid_yield():
    quote = make_quote()

    assert quote.mid_yield == Decimal("0.070")


def test_rejects_bid_greater_than_ask():
    with pytest.raises(ValidationError):
        make_quote(bid="0.08", ask="0.07")


def test_rejects_naive_timestamp():
    with pytest.raises(ValidationError):
        make_quote(observed_at=datetime(2024, 1, 1, 10, 0))


def test_quote_is_immutable():
    quote = make_quote()

    with pytest.raises(ValidationError):
        quote.bid_yield = Decimal("0.05")


def test_store_upsert_and_get():
    store = MarketDataStore()
    quote = make_quote()

    store.upsert(quote)

    assert store.get("BOND-001") == quote


def test_store_rejects_older_quote():
    store = MarketDataStore()

    newer = make_quote(observed_at=datetime(2024, 1, 1, 11, 0, tzinfo=UTC))
    older = make_quote(observed_at=datetime(2024, 1, 1, 10, 0, tzinfo=UTC))

    store.upsert(newer)

    with pytest.raises(ValueError):
        store.upsert(older)

    assert store.get("BOND-001") == newer


def test_store_delete():
    store = MarketDataStore()
    store.upsert(make_quote())

    assert store.delete("BOND-001") is True
    assert store.get("BOND-001") is None
    assert store.delete("BOND-001") is False


def test_store_list_quotes():
    store = MarketDataStore()
    store.upsert(make_quote())

    assert len(store.list_quotes()) == 1
