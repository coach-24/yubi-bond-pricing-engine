from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CashFlowResponse(BaseModel):
    """One scheduled bond payment returned by the API."""

    model_config = ConfigDict(frozen=True)

    accrual_start: date
    accrual_end: date
    payment_date: date
    year_fraction: Decimal
    coupon_amount: Decimal
    principal_amount: Decimal
    total_amount: Decimal


class StressScenarioResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    shock_bps: int
    stressed_yield: Decimal
    stressed_price: Decimal
    price_change: Decimal
    percentage_change: Decimal


class BondPricingResponse(BaseModel):
    """Complete bond valuation result."""

    model_config = ConfigDict(frozen=True)

    bond_id: str
    currency: str
    valuation_date: date
    annual_yield: Decimal
    compounding_frequency: int
    dirty_price: Decimal
    accrued_interest: Decimal
    clean_price: Decimal
    macaulay_duration: Decimal
    modified_duration: Decimal
    convexity: Decimal
    cash_flows: list[CashFlowResponse]
    yield_to_maturity: Decimal
    dv01: Decimal
    stress_scenarios: list[StressScenarioResponse]


class ElasticityRequest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    original_price: Decimal = Field(gt=0)
    new_price: Decimal = Field(gt=0)
    original_quantity: Decimal = Field(ge=0)
    new_quantity: Decimal = Field(ge=0)


class ElasticityResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    elasticity: Decimal
    classification: str
    price_change_percent: Decimal
    quantity_change_percent: Decimal


class DemandForecastRequest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    baseline_price: Decimal = Field(gt=0)
    baseline_quantity: Decimal = Field(gt=0)
    proposed_price: Decimal = Field(gt=0)
    price_elasticity: Decimal = Field(le=0)


class DemandForecastResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    baseline_revenue: Decimal
    projected_quantity: Decimal
    projected_revenue: Decimal
    quantity_change_percent: Decimal
    revenue_change_percent: Decimal
    elasticity: Decimal
    classification: str
