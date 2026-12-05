from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.market_data.freshness import validate_quote_freshness
from src.market_data.models import MarketQuote


def make_quote(observed_at):
    return MarketQuote(
        bond_id="FRESHNESS-001",
        valuation_date="2026-12-05",
        observed_at=observed_at,
        bid_yield=Decimal("0.069"),
        ask_yield=Decimal("0.071"),
        source="test-provider",
    )


def test_fresh_quote_is_accepted():
    now = datetime.now(UTC)
    quote = make_quote(now - timedelta(minutes=2))

    validate_quote_freshness(quote, now=now)


def test_quote_at_five_minute_boundary_is_accepted():
    now = datetime.now(UTC)
    quote = make_quote(now - timedelta(minutes=5))

    validate_quote_freshness(quote, now=now)


def test_stale_quote_is_rejected():
    now = datetime.now(UTC)
    quote = make_quote(now - timedelta(minutes=6))

    with pytest.raises(ValueError, match="stale"):
        validate_quote_freshness(quote, now=now)


def test_future_quote_is_rejected():
    now = datetime.now(UTC)
    quote = make_quote(now + timedelta(minutes=1))

    with pytest.raises(ValueError, match="future"):
        validate_quote_freshness(quote, now=now)


def test_naive_current_time_is_rejected():
    now = datetime.now(UTC)
    quote = make_quote(now)

    with pytest.raises(ValueError, match="timezone-aware"):
        validate_quote_freshness(
            quote,
            now=datetime(2026, 12, 5, 10, 0),
        )
