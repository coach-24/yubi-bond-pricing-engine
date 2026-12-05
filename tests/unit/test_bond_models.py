from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.bonds.models import (
    BondPricingRequest,
    BondTerms,
    MarketData,
)
from src.cashflows.scheduler import CouponFrequency
from src.conventions.day_count import DayCountConvention


def create_bond():
    return BondTerms(
        bond_id="BOND-001",
        face_value=Decimal(1000),
        annual_coupon_rate=Decimal("0.08"),
        issue_date=date(2023, 1, 1),
        maturity_date=date(2028, 1, 1),
        coupon_frequency=CouponFrequency.SEMIANNUAL,
        day_count_convention=DayCountConvention.ACT_365F,
    )


def create_market_data():
    return MarketData(
        valuation_date=date(2024, 1, 1),
        annual_yield=Decimal("0.07"),
        compounding_frequency=2,
        market_price=Decimal(1050),
    )


def test_valid_bond_creation():
    bond = create_bond()
    assert bond.bond_id == "BOND-001"
    assert bond.face_value == Decimal(1000)


def test_default_currency_is_inr():
    assert create_bond().currency == "INR"


def test_negative_face_value_is_rejected():
    with pytest.raises(ValidationError):
        BondTerms(
            bond_id="BOND-001",
            face_value=Decimal(-100),
            annual_coupon_rate=Decimal("0.08"),
            issue_date=date(2023, 1, 1),
            maturity_date=date(2028, 1, 1),
            coupon_frequency=CouponFrequency.ANNUAL,
            day_count_convention=DayCountConvention.ACT_365F,
        )


def test_negative_coupon_rate_is_rejected():
    with pytest.raises(ValidationError):
        BondTerms(
            bond_id="BOND-001",
            face_value=Decimal(1000),
            annual_coupon_rate=Decimal("-0.01"),
            issue_date=date(2023, 1, 1),
            maturity_date=date(2028, 1, 1),
            coupon_frequency=CouponFrequency.ANNUAL,
            day_count_convention=DayCountConvention.ACT_365F,
        )


def test_maturity_before_issue_is_rejected():
    with pytest.raises(ValidationError):
        BondTerms(
            bond_id="BOND-001",
            face_value=Decimal(1000),
            annual_coupon_rate=Decimal("0.08"),
            issue_date=date(2028, 1, 1),
            maturity_date=date(2023, 1, 1),
            coupon_frequency=CouponFrequency.ANNUAL,
            day_count_convention=DayCountConvention.ACT_365F,
        )


def test_invalid_currency_is_rejected():
    with pytest.raises(ValidationError):
        BondTerms(
            bond_id="BOND-001",
            face_value=Decimal(1000),
            annual_coupon_rate=Decimal("0.08"),
            issue_date=date(2023, 1, 1),
            maturity_date=date(2028, 1, 1),
            coupon_frequency=CouponFrequency.ANNUAL,
            day_count_convention=DayCountConvention.ACT_365F,
            currency="india",
        )


def test_valid_market_data():
    market = create_market_data()
    assert market.annual_yield == Decimal("0.07")
    assert market.compounding_frequency == 2


def test_invalid_market_yield_is_rejected():
    with pytest.raises(ValidationError):
        MarketData(
            valuation_date=date(2024, 1, 1),
            annual_yield=Decimal(-2),
            compounding_frequency=2,
        )


def test_non_positive_market_price_is_rejected():
    with pytest.raises(ValidationError):
        MarketData(
            valuation_date=date(2024, 1, 1),
            annual_yield=Decimal("0.07"),
            market_price=Decimal(0),
        )


def test_valid_bond_pricing_request():
    request = BondPricingRequest(
        bond=create_bond(),
        market=create_market_data(),
    )
    assert request.bond.bond_id == "BOND-001"


def test_valuation_before_issue_is_rejected():
    market = MarketData(
        valuation_date=date(2022, 1, 1),
        annual_yield=Decimal("0.07"),
    )
    with pytest.raises(ValidationError):
        BondPricingRequest(bond=create_bond(), market=market)


def test_valuation_on_maturity_is_rejected():
    market = MarketData(
        valuation_date=date(2028, 1, 1),
        annual_yield=Decimal("0.07"),
    )
    with pytest.raises(ValidationError):
        BondPricingRequest(bond=create_bond(), market=market)


def test_bond_model_is_immutable():
    bond = create_bond()
    with pytest.raises(ValidationError):
        bond.bond_id = "BOND-002"


def test_extra_bond_fields_are_rejected():
    with pytest.raises(ValidationError):
        BondTerms(
            bond_id="BOND-001",
            face_value=Decimal(1000),
            annual_coupon_rate=Decimal("0.08"),
            issue_date=date(2023, 1, 1),
            maturity_date=date(2028, 1, 1),
            coupon_frequency=CouponFrequency.ANNUAL,
            day_count_convention=DayCountConvention.ACT_365F,
            unknown_field="unexpected",
        )
