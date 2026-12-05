from datetime import UTC, datetime
from decimal import Decimal

from src.market_data.models import MarketQuote
from src.market_data.store import MarketDataStore


def create_quote():
    return MarketQuote(
        bond_id="PERSIST-001",
        valuation_date="2026-12-05",
        observed_at=datetime.now(UTC),
        bid_yield=Decimal("0.069"),
        ask_yield=Decimal("0.071"),
        source="test-provider",
    )


def test_quote_survives_store_restart(tmp_path):
    db_path = tmp_path / "market_data.db"

    first_store = MarketDataStore(db_path)
    quote = create_quote()

    first_store.upsert(quote)
    first_store.close()

    second_store = MarketDataStore(db_path)

    try:
        retrieved = second_store.get("PERSIST-001")

        assert retrieved is not None
        assert retrieved.bond_id == "PERSIST-001"
        assert retrieved.mid_yield == Decimal("0.070")
    finally:
        second_store.close()


def test_database_persists_multiple_quotes(tmp_path):
    db_path = tmp_path / "market_data.db"

    store = MarketDataStore(db_path)

    try:
        first = create_quote()
        second = MarketQuote(
            bond_id="PERSIST-002",
            valuation_date="2026-12-05",
            observed_at=datetime.now(UTC),
            bid_yield=Decimal("0.079"),
            ask_yield=Decimal("0.081"),
            source="test-provider",
        )

        store.upsert(first)
        store.upsert(second)

        quotes = store.list_quotes()

        assert len(quotes) == 2
        assert {quote.bond_id for quote in quotes} == {
            "PERSIST-001",
            "PERSIST-002",
        }
    finally:
        store.close()
