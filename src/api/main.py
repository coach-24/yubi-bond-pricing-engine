
from fastapi import FastAPI, HTTPException

from src.analytics.risk import calculate_risk_metrics
from src.analytics.sensitivity import calculate_sensitivity
from src.api.schemas import (
    BondPricingResponse,
    CashFlowResponse,
    DemandForecastRequest,
    DemandForecastResponse,
    ElasticityRequest,
    ElasticityResponse,
    StressScenarioResponse,
)
from src.bonds.models import BondPricingRequest
from src.cashflows.scheduler import generate_cash_flows
from src.elasticity.demand_response import forecast_bond_demand
from src.elasticity.model import calculate_price_elasticity
from src.market_data.freshness import validate_quote_freshness
from src.market_data.models import MarketQuote
from src.market_data.store import market_data_store
from src.pricing.accrued_interest import calculate_accrued_interest
from src.pricing.clean_price import calculate_clean_price
from src.pricing.discounting import price_cash_flows
from src.pricing.ytm import yield_to_maturity

app = FastAPI(
    title="Yubi Bond Pricing Engine",
    description="High-precision deterministic bond pricing platform",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "bond-pricing-engine",
    }


@app.post("/market-data", response_model=MarketQuote)
def publish_market_quote(quote: MarketQuote):
    try:
        return market_data_store.upsert(quote)
    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc


@app.get(
    "/market-data/{bond_id}",
    response_model=MarketQuote,
)
def get_market_quote(bond_id: str):
    quote = market_data_store.get(bond_id)

    if quote is None:
        raise HTTPException(
            status_code=404,
            detail="Market quote not found.",
        )

    return quote


@app.post("/price", response_model=BondPricingResponse)
def price_bond(request: BondPricingRequest):
    bond = request.bond
    market = request.market

    # Prefer stored market data when available.
    quote = market_data_store.get(bond.bond_id)

    if quote is not None:
        if quote.valuation_date != market.valuation_date:
            raise HTTPException(
                status_code=409,
                detail="Market quote valuation date does not match pricing date.",
            )

        try:
            validate_quote_freshness(quote)
        except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail=str(exc),
            ) from exc

        market = market.model_copy(update={"annual_yield": quote.mid_yield})

    try:
        all_cash_flows = generate_cash_flows(
            issue_date=bond.issue_date,
            maturity_date=bond.maturity_date,
            face_value=bond.face_value,
            annual_coupon_rate=bond.annual_coupon_rate,
            frequency=bond.coupon_frequency,
            convention=bond.day_count_convention,
        )

        # Exclude payments occurring on or before valuation date.
        future_cash_flows = [
            cf for cf in all_cash_flows if cf.payment_date > market.valuation_date
        ]

        if not future_cash_flows:
            raise ValueError("No future cash flows available for pricing.")

        dirty_price = price_cash_flows(
            cash_flows=future_cash_flows,
            valuation_date=market.valuation_date,
            annual_yield=market.annual_yield,
            convention=bond.day_count_convention,
            compounding_frequency=market.compounding_frequency,
        )

        accrued = calculate_accrued_interest(
            cash_flows=all_cash_flows,
            settlement_date=market.valuation_date,
            convention=bond.day_count_convention,
        )

        clean = calculate_clean_price(
            dirty_price=dirty_price,
            accrued_interest=accrued,
        )

        # Reuse the dirty price already calculated above.
        risk = calculate_risk_metrics(
            cash_flows=future_cash_flows,
            valuation_date=market.valuation_date,
            annual_yield=market.annual_yield,
            convention=bond.day_count_convention,
            compounding_frequency=market.compounding_frequency,
            precomputed_dirty_price=dirty_price,
        )

        # Reuse the same base price for sensitivity analysis.
        sensitivity = calculate_sensitivity(
            cash_flows=future_cash_flows,
            valuation_date=market.valuation_date,
            annual_yield=market.annual_yield,
            convention=bond.day_count_convention,
            compounding_frequency=market.compounding_frequency,
            precomputed_base_price=dirty_price,
        )

        if market.market_price is None:
            calculated_ytm = market.annual_yield
        else:
            calculated_ytm = yield_to_maturity(
                cash_flows=future_cash_flows,
                valuation_date=market.valuation_date,
                target_price=market.market_price,
                convention=bond.day_count_convention,
                compounding_frequency=market.compounding_frequency,
            )

        cash_flow_results = [
            CashFlowResponse(
                accrual_start=cf.accrual_start,
                accrual_end=cf.accrual_end,
                payment_date=cf.payment_date,
                year_fraction=cf.year_fraction,
                coupon_amount=cf.coupon_amount,
                principal_amount=cf.principal_amount,
                total_amount=cf.total_amount,
            )
            for cf in future_cash_flows
        ]

        return BondPricingResponse(
            bond_id=bond.bond_id,
            currency=bond.currency,
            valuation_date=market.valuation_date,
            annual_yield=market.annual_yield,
            compounding_frequency=market.compounding_frequency,
            dirty_price=dirty_price,
            accrued_interest=accrued,
            clean_price=clean,
            cash_flows=cash_flow_results,
            macaulay_duration=risk.macaulay_duration,
            modified_duration=risk.modified_duration,
            convexity=risk.convexity,
            yield_to_maturity=calculated_ytm,
            dv01=sensitivity.dv01,
            stress_scenarios=[
                StressScenarioResponse(
                    shock_bps=scenario.shock_bps,
                    stressed_yield=scenario.stressed_yield,
                    stressed_price=scenario.stressed_price,
                    price_change=scenario.price_change,
                    percentage_change=scenario.percentage_change,
                )
                for scenario in sensitivity.stress_scenarios
            ],
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@app.post(
    "/elasticity",
    response_model=ElasticityResponse,
)
def calculate_elasticity(request: ElasticityRequest):
    try:
        result = calculate_price_elasticity(
            original_price=request.original_price,
            new_price=request.new_price,
            original_quantity=request.original_quantity,
            new_quantity=request.new_quantity,
        )

        return ElasticityResponse(
            elasticity=result.elasticity,
            classification=result.classification,
            price_change_percent=result.price_change_percent,
            quantity_change_percent=result.quantity_change_percent,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@app.post(
    "/demand-forecast",
    response_model=DemandForecastResponse,
)
def demand_forecast(request: DemandForecastRequest):
    try:
        result = forecast_bond_demand(
            baseline_price=request.baseline_price,
            baseline_quantity=request.baseline_quantity,
            proposed_price=request.proposed_price,
            price_elasticity=request.price_elasticity,
        )

        return DemandForecastResponse(
            baseline_revenue=result.baseline_revenue,
            projected_quantity=result.projected_quantity,
            projected_revenue=result.projected_revenue,
            quantity_change_percent=result.quantity_change_percent,
            revenue_change_percent=result.revenue_change_percent,
            elasticity=result.elasticity,
            classification=result.classification,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc
