# Final Audit Report — Yubi Bond Pricing Engine

**Audit date:** 2026-12-05 (Asia/Calcutta)  
**Repository state:** branch `master`, no commits; project files were already untracked. No commit SHA is available.  
**Scope:** source, tests, performance scripts, `pyproject.toml`, `uv.lock`, README, sample-data/docs inventory, and local verification.

## A. Executive summary

The repository has a clear small-service layout and a useful deterministic test
suite. The core day-count and schedule code has broad unit coverage. The audit
found two related ICMA integration defects and fixed both: risk analytics did
not use ICMA reference metadata, and discount-time metadata could begin after
the valuation date when only future cash flows were passed. Added regression
tests now exercise ICMA pricing, YTM, risk, sensitivity, and a payment delayed
beyond maturity.

**Audit disposition:** 7 findings registered; 2 fixed; 5 remain unresolved or
require deployment/domain work. Final local verification: Ruff passed, Ruff
format check passed, mypy passed, and 187 tests passed (2 dependency deprecation
warnings). Docker was not tested because Docker and a Dockerfile are absent.
The requested clean installation, representative challenge-data run, full
hardware/profile measurements, and a known-provenance actual HTTP benchmark
were not completed. **Submission readiness: NOT READY FOR SUBMISSION** because
the challenge-data execution path and container verification are absent.

## B. Seven-audit scorecard

| Audit | Status | Findings and fixes | Tests | Remaining risk |
|---|---|---|---|---|
| 1. Financial correctness and ICMA | PASS WITH LIMITATIONS | Fixed ICMA risk discount-time metadata and backward reference-period extension. | 2 added; schedule/day-count coverage retained. | No independent external golden-value suite; payment-date settlement convention remains code-defined. |
| 2. YTM, risk, sensitivity | PASS WITH LIMITATIONS | YTM and sensitivity price through the shared ICMA discount-time path; risk now uses the same time. | ICMA integration regression added. | Full convention matrix and independent convexity/DV01 goldens were not added in this audit. |
| 3. Numerical stability and validation | PASS WITH LIMITATIONS | Existing validation rejects many invalid values. | Existing adversarial tests pass. | Validation is inconsistent across all public functions; NaN/infinity, Decimal overflow, and type boundaries need a dedicated audit. |
| 4. Adversarial tests and invariants | PASS WITH LIMITATIONS | Existing deterministic invariant and edge-case suites pass. | 187 total tests. | Missing requested randomized/concurrent quote tests and several century/year-boundary/API malformed-payload cases. |
| 5. SQLite and market data | PASS WITH LIMITATIONS | Existing store uses transactions, WAL for file DBs, timeout, and per-instance lock. | Persistence/freshness/API tests pass. | Multi-process concurrency, malformed stored JSON, and equal-timestamp overwrite policy are not fully specified/tested. |
| 6. Performance | PASS WITH LIMITATIONS | Ran pure demand and in-process API benchmarks; separate HTTP script succeeded against a pre-existing local server. | Benchmark scripts unchanged. | HTTP server provenance was not verified; no memory/CPU profiling, workload scaling, or 10x measurement. |
| 7. API, deployment, submission | FAIL | README and submission notes created. | API tests pass. | No Dockerfile or sample dataset; open-ended dependency constraints; clean install/container execution not verified. |

## C. Detailed findings register

| ID | Audit | Severity | File | Finding | Fix | Status |
|---|---|---|---|---|---|---|
| YB-01 | 1/2 | High | `src/analytics/risk.py` | Risk calculation called `year_fraction` without ICMA reference periods, so ICMA pricing/YTM could work while risk failed. | Route risk time through the shared pricing discount-time function. | Fixed |
| YB-02 | 1 | High | `src/pricing/discounting.py` | With only future flows available, the first metadata period could start after valuation; ICMA did not cover that interval. | Extend quasi-coupon periods backward from the existing first boundary, retaining month/EOM behavior; check each cash flow's reference periods, frequency, and stored fraction. | Fixed |
| YB-03 | 7 | Medium | `pyproject.toml`, `uv.lock` | Project constraints use open-ended `>=` versions and include lint/test tools as runtime dependencies. Lock exists, but project metadata does not itself enforce strict pins. | Not changed; restructuring dependency groups without `uv`/lock regeneration risked making lock metadata inconsistent. | Open |
| YB-04 | 7 | High | repository root | No `Dockerfile`, and `sample_data/` has no files; the one-command container run and sample evaluation path cannot be verified. | README records the gap; no container workflow invented without a specified evaluation dataset. | Open |
| YB-05 | 3 | Medium | `src/pricing/discounting.py`, analytics APIs, request models | Finite/type/precision validation is uneven among direct public calculations; invalid Decimal edge cases may escape consistent `ValueError` handling. | No broad changes made without a shared validation design and full regression matrix. | Open |
| YB-06 | 5 | Medium | `src/market_data/store.py` | `RLock` is per store instance; correctness across workers depends on SQLite transaction/locking. Equal timestamps replace existing quotes, but the tie policy is implicit. | Not changed; document/decide equal-time precedence and add multi-process tests. | Open |
| YB-07 | 6 | Medium | `tests/performance/` | The in-process benchmark is distinct from HTTP; an HTTP benchmark ran against an existing listener after this audit could not bind port 8000, so it is not attributable to this code revision. No memory/CPU or 10x profile evidence. | Reported separately; no performance claim inferred from it. | Open |

## D. Financial correctness assessment

**Day count and schedule.** The source implements ACT/360 and ACT/365F as
actual days over fixed denominators, ACT/ACT ISDA by calendar-year segments,
ACT/ACT ICMA by reference-period overlap, and both 30/360 variants. Scheduler
tests cover all stub types, monthly month-end behavior, business-day shifts,
and principal repayment. The audit ran, but did not independently regenerate,
every convention/date combination in the requested matrix.

**ICMA.** For each reference-period overlap, the implementation uses
`actual_overlap_days / (reference_period_days * coupon_frequency)`. The pricing
discount time applies the same reference-period basis to `DF(t) =
(1 + y/m)^(-m*t)`. Pricing checks that metadata exists for every flow, that
coupon frequencies agree, and that metadata reproduces each flow's stored
year fraction. Where only future flows are present, quasi-periods are extended
backward from the first available schedule boundary; delayed payments extend
forward from the last boundary. The extension inherits the adjacent date's
month-end status. Regression tests cover an irregular schedule, valuation
inside a reference interval, YTM recovery, analytics, and a delayed maturity
payment. No external convention library was used as an independent oracle.

**Accrued/clean price, YTM, risk, and sensitivity.** Accrued interest uses
elapsed/full coupon fraction and returns zero on coupon dates; clean price is
dirty price minus accrued. YTM uses bisection and price as its objective.
Macaulay duration is PV-weighted time; modified duration divides by
`1 + y/m`; convexity uses the periodic-compounding derivative expression.
DV01 is estimated by central finite difference. Existing tests and new ICMA
regressions pass, but the full independent formula matrix requested in the
brief was not produced.

**Elasticity and demand forecast.** Elasticity uses the midpoint arc formula.
Forecasting assumes constant elasticity, `Q2 = Q1 * (P2/P1)^elasticity`; it is
a scenario model and not a fitted market-demand model. This assumption is now
stated in README/SUBMISSION. No forecast accuracy claim is made.

## E. Engineering quality assessment

Architecture has separated calculation, API, and persistence modules, and
Ruff/mypy checks are clean. Pydantic models and existing calculation guards
provide meaningful validation in common paths. Two dependency warnings remain:
FastAPI telemetry imports deprecated `opentelemetry._logs`, and Starlette
warns that `httpx` support in `TestClient` is deprecated. Do not suppress these
warnings; plan upgrades after compatibility review.

SQLite is configured with WAL for file-backed stores, a 10-second busy timeout,
`BEGIN IMMEDIATE` upserts, rollback on failure, and parameterized SQL. The lock
protects a store instance's shared connection; SQLite locking governs separate
connections/processes. This is reasonable for a challenge-scale single-node
service, not evidence for high write throughput or distributed deployment.
Database path is currently repository-relative and should be configurable.

The lockfile records resolved package versions and hashes, but project
dependency ranges are open-ended and testing tools are in the runtime list.
No dependency installation from a clean environment was run. A README and
SUBMISSION file were added; the project has no Dockerfile or sample evaluation
data. No secrets were found in the inspected tracked-source/config files; no
formal security scan was run.

## F. Performance report

Environment: Windows 10 build 26300, Python 3.11.9. CPU model, memory, and
process CPU/RSS were not recorded.

| Benchmark type | Workload | Average | p50 | p95 | p99 | Throughput |
|---|---:|---:|---:|---:|---:|---:|
| Pure demand calculation | 5,000 iterations; 250 warm-up | 44.191 µs | 37.000 µs | 60.200 µs | 140.800 µs | 22,416 calculations/s |
| In-process FastAPI `TestClient` | 100 requests; 10 warm-up | 6.159 ms | 5.941 ms | 8.212 ms | 9.102 ms | 162.32 requests/s |
| Actual HTTP benchmark script | 100 requests; concurrency 5; 10 warm-up | 23.913 ms | 21.597 ms | 33.800 ms | 56.112 ms | 196.01 requests/s |

The HTTP benchmark reached a healthy service on `127.0.0.1:8000`, but starting
the repository app failed because the port was already occupied. Its reported
numbers therefore have unknown server provenance and are not used to compare
or claim performance for this revision. The in-process and HTTP results must
not be compared as equivalent. No previous benchmark artifact was present.
No profiler, memory measurement, concurrency sweep, or 10x workload was run.
The likely costs to profile next are repeated Decimal discount/repricing,
synchronous work in request handlers, and SQLite contention; these are
hypotheses, not measured bottlenecks.

## G. Final verification evidence

Baseline commands were run through the repository `.venv` (using system
`python` initially selected the wrong interpreter; the corrected virtualenv
baseline is recorded here):

- `ruff check src tests`: **All checks passed**.
- `ruff format --check src tests`: **55 files already formatted**.
- `mypy src`: **Success, 27 source files**.
- `pytest -q`: **185 passed, 2 warnings**.

Final commands:

- `ruff check src tests`: **All checks passed**.
- `ruff format --check src tests`: **56 files already formatted**.
- `mypy src`: **Success, 27 source files**.
- `pytest -q`: **187 passed, 2 warnings**, 1.26 seconds.
- Demand and in-process benchmark outputs are in section F.
- HTTP benchmark completed, with the provenance limitation in section F.
- Docker build/run: **not tested**; Docker command is unavailable and no
  Dockerfile exists.
- Fresh locked install/sample evaluation run: **not tested**.

No tests were removed or weakened. Two tests were added in
`tests/unit/test_icma_analytics_integration.py`.

## H. Remaining risks

| Severity | Risk | Consequence | Recommended action |
|---|---|---|---|
| High | No Dockerfile/sample evaluation input | Cannot verify a required container submission or the challenge's three-minute evaluation target. | Provide the challenge data contract; add and test a reproducible container entry point. |
| Medium | Open-ended package requirements and mixed dependency groups | Future resolution can change behavior and deployment includes test tooling. | Separate runtime/dev groups, pin versions, regenerate and verify `uv.lock`. |
| Medium | Uneven Decimal finite/type validation | Direct callers or malformed requests may trigger inconsistent errors or arithmetic exceptions. | Define shared validators and add NaN/infinity/overflow/API error regressions. |
| Medium | Multi-process and equal timestamp quote semantics untested | Concurrent writers or tie updates may have behavior users cannot predict. | Specify tie precedence and test two independent store instances/processes. |
| Medium | Performance evidence incomplete | No defensible capacity or 10x bottleneck statement. | Benchmark a known server build at concurrency levels with CPU/RSS profiling. |
| Low | Dependency deprecation warnings | Future dependency upgrades may break test client behavior or telemetry. | Review supported `httpx`/Starlette/FastAPI combinations and update lock. |

## I. Final submission readiness

**NOT READY FOR SUBMISSION.** The financial integration defect is fixed and
local tests/static checks pass, but the repository cannot yet demonstrate a
clean reproducible install, execution against the challenge's sample data, or
the requested deployment workflow. Add the evaluation data contract and
container/run entry point, then verify them before submitting. Do not describe
this repository as production-ready based on this audit.
