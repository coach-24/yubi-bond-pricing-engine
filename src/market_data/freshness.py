from datetime import UTC, datetime, timedelta

from src.market_data.models import MarketQuote

MAX_QUOTE_AGE = timedelta(minutes=5)
CLOCK_SKEW_TOLERANCE = timedelta(seconds=30)


def validate_quote_freshness(
    quote: MarketQuote,
    now: datetime | None = None,
) -> None:
    if now is None:
        now = datetime.now(UTC)

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("Current time must be timezone-aware.")

    observed_at = quote.observed_at.astimezone(UTC)
    current_time = now.astimezone(UTC)

    age = current_time - observed_at

    if age < -CLOCK_SKEW_TOLERANCE:
        raise ValueError("Market quote timestamp is in the future.")

    if age > MAX_QUOTE_AGE:
        raise ValueError(
            "Market quote is stale. A quote no older than 5 minutes is required."
        )
