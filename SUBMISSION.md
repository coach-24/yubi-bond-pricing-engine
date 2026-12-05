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

Automated tests cover schedule continuity, positive accrual fractions, coupon calculations, principal repayment, clean/dirty price consistency, day-count cases, pricing, and API behavior. Market quotes require timezone-aware timestamps; older quotes are rejected and freshness is checked during pricing. SQLite uses WAL, transactional writes, a busy timeout, and an in-process lock per store instance. Multi-process stress behavior has not been independently benchmarked.

## 6. Empirical Benchmarks and Performance Metrics

Latest recorded local checks: **190 tests passed**, Ruff passed, and Mypy passed across 27 source files. Five of five synthetic sample evaluation cases passed.

Demand-response microbenchmark: 1,000 warm-up iterations and 10,000 measured iterations; average 43.433 µs, P50 37.000 µs, P95 58.900 µs, P99 98.700 µs, throughput 22,840 calculations/second. This measures the demand-response calculation only, not full API or bond-pricing throughput.

Environment recorded: Windows, Python 3.11.9. CPU model, memory profile, and CPU profile were not captured. The five-case dataset is synthetic and project-generated; no official challenge dataset was supplied.

## 7. Trade-Off Analysis and Scalability Limits

`Decimal` favors financial precision over raw arithmetic speed. SQLite reduces operational complexity but can become a write-contention bottleneck under many concurrent writers. At 10× workload, likely pressure points are repeated Decimal discounting/schedule calculations and synchronous API plus SQLite operations; this scale has not been measured. The next step is representative profiling, then safe caching of immutable schedule data and migration to a managed database if write contention is demonstrated. No 10× load test or memory/CPU profile is claimed. A Dockerfile/container workflow has not been implemented or verified.

## 8. AI Assistance Audit Log

Tools used: ChatGPT (GPT-6) for implementation guidance, debugging, test design, and documentation; OpenAI Codex for repository audit, code changes, and regression testing.

An AI-assisted evaluation script initially derived face value from the final cash flow when validating total principal repayment. This made the check circular. The validator was corrected to compare total principal payments against the original bond face value from the input terms. Codex also identified ICMA discount-time integration defects affecting risk analytics and valuation-date handling; fixes and regression tests were added. AI-generated changes were reviewed and run through the local test and quality-check suite.
