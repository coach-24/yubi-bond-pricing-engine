from datetime import date, datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
    model_validator,
)


class MarketQuote(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    bond_id: str = Field(min_length=1, max_length=64)
    valuation_date: date
    observed_at: datetime
    bid_yield: Decimal
    ask_yield: Decimal
    source: str = Field(min_length=1, max_length=100)

    @field_validator("bond_id", "source")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be empty.")
        return value

    @field_validator("observed_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("observed_at must include a timezone.")
        return value

    @field_validator("bid_yield", "ask_yield")
    @classmethod
    def validate_yield(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("Yield must be finite.")
        return value

    @model_validator(mode="after")
    def validate_quote(self):
        if self.bid_yield > self.ask_yield:
            raise ValueError("Bid yield cannot exceed ask yield.")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def mid_yield(self) -> Decimal:
        return (self.bid_yield + self.ask_yield) / Decimal(2)
