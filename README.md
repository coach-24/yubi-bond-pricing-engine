# Yubi Bond Pricing Engine

**Problem Statement 1 — High-Precision Bond Pricing Engine**

A deterministic Python bond-pricing library and FastAPI service for contractual bond terms, market yields, coupon cash flows, day-count conventions, accrued interest, risk analytics, and price-elasticity scenarios.

## Capabilities

- Day-count conventions: ACT/360, ACT/365F, ACT/ACT ISDA, ACT/ACT ICMA, 30E/360, and 30/360 US.
- Annual, semiannual, quarterly, and monthly coupon schedules, including stub handling and end-of-month rules.
- Business-day adjustment and payment lags.
- Dirty price, clean price, accrued interest, and yield-to-maturity.
- Macaulay duration, modified duration, convexity, DV01, and yield-shock sensitivity.
- Validated market quotes with SQLite persistence and quote freshness checks.
- Midpoint price elasticity and constant-elasticity demand scenarios.

## Architecture

- `src/conventions/` — day-count and business-day conventions.
- `src/cashflows/` — coupon schedule and cash-flow generation.
- `src/pricing/` — discounting, accrued interest, clean price, and YTM.
- `src/analytics/` — duration, convexity, DV01, and sensitivity.
- `src/market_data/` — quote models and SQLite storage.
- `src/elasticity/` — elasticity and demand-response calculations.
- `src/api/` — FastAPI application and request/response schemas.
- `tests/` — unit, invariant, edge-case, and performance tests.
- `sample_data/bond_cases.json` — five synthetic evaluation cases.
- `scripts/evaluate.py` — sample-data evaluation runner.

Financial calculations use Python `Decimal`. The API uses FastAPI and Pydantic; SQLite stores market quotes.

## Requirements and reproducible setup

- Python 3.11
- `uv`
- `pyproject.toml` and the committed `uv.lock`

Sync the locked environment:

```powershell
uv sync --frozen --all-groups
```

Run the sample evaluation in one command:

```powershell
uv run --frozen --all-groups python scripts/evaluate.py
```

The evaluation runner reads `sample_data/bond_cases.json`, calls the `/price` API through FastAPI TestClient, and checks financial and cash-flow invariants. The five cases are synthetic project-generated examples, not an official challenge evaluation dataset.

## Run the API separately

```powershell
uv run --frozen uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

- API documentation: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

## API endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | Service health |
| `POST /price` | Bond pricing, cash flows, and risk metrics |
| `POST /market-data` | Store a timestamped market quote |
| `GET /market-data/{bond_id}` | Retrieve a stored quote |
| `POST /elasticity` | Calculate midpoint price elasticity |
| `POST /demand-forecast` | Estimate a constant-elasticity scenario |

Rates are decimal values: `0.08` represents 8%. Monetary and rate inputs should be supplied as decimal strings where applicable. A matching fresh stored market quote can take precedence over the manually supplied yield.

## Quality checks and benchmark

```powershell
uv run --frozen --all-groups ruff check src tests scripts
uv run --frozen --all-groups mypy src
uv run --frozen --all-groups pytest -q
uv run --frozen --all-groups python tests/performance/benchmark_demand_response.py
```

Latest recorded local results: 190 tests passed; Ruff passed; Mypy passed across 27 source files. The latest demand-response microbenchmark measured 10,000 iterations after 1,000 warm-ups: average 43.433 µs, P50 37.000 µs, P95 58.900 µs, P99 98.700 µs, and 22,840 calculations/second. This is a calculation-level benchmark, not end-to-end API throughput.

## Operational notes and limitations

The current project provides a local Python execution workflow. A Dockerfile/container workflow has not been implemented or verified. The included synthetic dataset is not an official evaluator dataset. The demand-response benchmark does not represent complete bond-pricing API capacity. See `SUBMISSION.md` for assumptions, trade-offs, known limitations, and the AI assistance audit.
