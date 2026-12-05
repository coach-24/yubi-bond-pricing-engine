from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.cashflows.scheduler import CouponFrequency
from src.conventions.day_count import DayCountConvention


class BondTerms(BaseModel):
    """Validated contractual details of a bond."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    bond_id: str = Field(min_length=1)
    face_value: Decimal = Field(gt=Decimal(0))
    annual_coupon_rate: Decimal = Field(ge=Decimal(0))

    issue_date: date
    maturity_date: date

    coupon_frequency: CouponFrequency
    day_count_convention: DayCountConvention

    currency: str = Field(
        default="INR",
        min_length=3,
        max_length=3,
        pattern=r"^[A-Z]{3}$",
    )

    @model_validator(mode="after")
    def validate_dates(self):
        if self.maturity_date <= self.issue_date:
            raise ValueError("Maturity date must be after issue date.")
        return self


class MarketData(BaseModel):
    """Market inputs used during bond valuation."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    valuation_date: date
    annual_yield: Decimal
    compounding_frequency: int = Field(default=2, gt=0)
    market_price: Decimal | None = Field(
        default=None,
        gt=Decimal(0),
    )

    @model_validator(mode="after")
    def validate_yield_domain(self):
        if self.annual_yield <= -Decimal(self.compounding_frequency):
            raise ValueError(
                "Yield must be greater than negative compounding frequency."
            )
        return self


class BondPricingRequest(BaseModel):
    """Combines bond terms and market inputs for pricing."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )

    bond: BondTerms
    market: MarketData

    @model_validator(mode="after")
    def validate_valuation_date(self):
        if self.market.valuation_date < self.bond.issue_date:
            raise ValueError("Valuation date cannot be before bond issue date.")

        if self.market.valuation_date >= self.bond.maturity_date:
            raise ValueError("Valuation date must be before bond maturity date.")

        return self
