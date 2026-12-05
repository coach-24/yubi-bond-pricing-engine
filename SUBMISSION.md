# Problem 1 — High-Precision Bond Pricing Engine

**Candidate Name:** GUNUPURU VISHNU VARDHAN  
**Institution & Roll Identifier:** VIT AP UNIVERSITY | 23BCE9582  
**GitHub Repository:** https://github.com/coach-24/yubi-bond-pricing-engine  
**Target Commit Hash:** [INSERT FINAL 7–40 CHARACTER COMMIT SHA BEFORE SUBMISSION]

## 1. Problem Definition

Bond valuation requires deterministic treatment of contractual terms, market yields, coupon schedules, day-count conventions, and accrued interest. Date or convention errors can materially distort prices and risk measures. The system accepts bond terms and market inputs and returns cash flows, dirty and clean prices, accrued interest, YTM, risk metrics, and demand-response scenarios.

## 2. Solution Approach and Use Case

A user submits bond terms and a valuation date/yield to `POST /price`. The service validates the inputs, generates contractual cash flows, discounts future payments, calculates accrued interest and risk measures, and returns a structured response. A matching fresh stored market quote can take precedence over the supplied yield. Separate endpoints calculate price elasticity and constant-elasticity demand scenarios.

The implementation uses Python 3.11, FastAPI, Pydantic, `Decimal`, and SQLite. Decimal arithmetic prioritizes controlled financial precision; SQLite keeps the challenge deployment simple but is not intended as a distributed high-write store.

## 3. User Interface Design

No separate graphical user interface is included. The user-facing interface is a REST API with interactive Swagger documentation at `/docs`.

## 4. System Architecture and Technical Approach

Modules separate conventions, cash-flow scheduling, pricing, analytics, market data, elasticity, and API schemas. Supported day counts are ACT/360, ACT/365F, ACT/ACT ISDA, ACT/ACT ICMA, 30E/360, and 30/360 US. Schedules support annual, semiannual, quarterly, and monthly coupons, stubs, end-of-month handling, business-day adjustment, and payment lags.

For nominal annual yield `y`, compounding frequency `m`, and convention-derived time `t`, the discount factor is `DF(t) = (1 + y/m)^(-m*t)`. Dirty price is the sum of discounted future cash flows; clean price equals dirty price minus accrued interest. ACT/ACT ICMA uses reference coupon periods. YTM is solved by bisection. Risk analytics calculate PV-weighted Macaulay duration, modified duration, convexity, and central-difference DV01. Elasticity uses the midpoint method; demand forecasting assumes constant elasticity and is a scenario estimate, not a market prediction.

## 5. Invariants, Concurrency and Edge Conditions

Tests cover schedule continuity, accrual fractions, coupon calculations, principal repayment, pricing, and API behavior. Market quotes require timezone-aware timestamps; stale quotes are rejected. SQLite uses WAL, transactions, a busy timeout, and per-instance locking. Multi-process stress behavior remains untested.


## 6. Empirical Benchmarks and Performance Metrics

The final validation completed 190 automated tests with zero failures. Ruff passed, Mypy reported no issues across 27 source files, and all five synthetic evaluation cases passed.

Concurrent API benchmarks were performed locally on Windows using Python 3.11.9:

| Concurrency | Requests | Throughput | Average latency | P95 latency |
|---:|---:|---:|---:|---:|
| 10 | 1,000 | 177.44 req/s | 53.794 ms | 114.114 ms |
| 50 | 2,000 | 135.36 req/s | 358.632 ms | 1,064.769 ms |
| 100 | 3,000 | 123.01 req/s | 790.557 ms | 2,342.771 ms |

All 6,000 requests completed successfully with zero failures. These are individual benchmark runs and should be interpreted as observed local performance, not production guarantees.

The demand-response microbenchmark measured 10,000 calculations after 1,000 warm-ups: average 43.433 microseconds, P50 37.000 microseconds, P95 58.900 microseconds, P99 98.700 microseconds, and throughput of 22,840 calculations/second. This is a calculation-level benchmark, not end-to-end API throughput.

The environment was Windows with Python 3.11.9, AMD Ryzen 7 7840HS, and approximately 16 GB RAM. CPU and memory profiling were not performed. The five-case evaluation dataset is synthetic and project-generated, not an official challenge dataset.

## 7. Trade-Off Analysis and Scalability Limits

`Decimal` favors financial precision over raw arithmetic speed. SQLite reduces operational complexity but can become a write-contention bottleneck under many concurrent writers. At 10× workload, likely pressure points are repeated Decimal discounting/schedule calculations and synchronous API plus SQLite operations; this scale has not been measured. The next step is representative profiling, then safe caching of immutable schedule data and migration to a managed database if write contention is demonstrated. No 10× load test or memory/CPU profile is claimed. A Dockerfile is included, but Docker image build and container execution have not been verified.

## 8. AI Assistance Audit Log

Tools used: ChatGPT (GPT-6) for implementation guidance, debugging, test design, and documentation; OpenAI Codex for repository audit, code changes, and regression testing.

An AI-assisted evaluation script initially derived face value from the final cash flow when validating total principal repayment. This made the check circular. The validator was corrected to compare total principal payments against the original bond face value from the input terms. Codex also identified ICMA discount-time integration defects affecting risk analytics and valuation-date handling; fixes and regression tests were added. AI-generated changes were reviewed and run through the local test and quality-check suite.
