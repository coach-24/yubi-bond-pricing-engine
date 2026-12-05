import argparse
import math
import statistics
import sys
import time
from decimal import Decimal
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.elasticity.demand_response import forecast_bond_demand


def percentile(values: list[int], percent: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(percent * len(ordered)) - 1)
    return ordered[index] / 1_000  # nanoseconds to microseconds


def run_benchmark(iterations: int, warmup: int) -> None:
    baseline_price = Decimal(100)
    baseline_quantity = Decimal(1000)
    proposed_price = Decimal(110)
    elasticity = Decimal("-1.5")

    def calculate():
        return forecast_bond_demand(
            baseline_price=baseline_price,
            baseline_quantity=baseline_quantity,
            proposed_price=proposed_price,
            price_elasticity=elasticity,
        )

    # Warm-up: allow Python and Decimal operations to initialize.
    for _ in range(warmup):
        calculate()

    durations = []
    total_start = time.perf_counter()

    for _ in range(iterations):
        start = time.perf_counter_ns()
        result = calculate()
        durations.append(time.perf_counter_ns() - start)

        if not result.projected_quantity.is_finite():
            raise RuntimeError("Benchmark produced a non-finite result.")

    total_seconds = time.perf_counter() - total_start

    average_us = statistics.mean(durations) / 1_000
    throughput = iterations / total_seconds

    print("\nDEMAND RESPONSE ENGINE BENCHMARK")
    print("--------------------------------")
    print(f"Warm-up iterations : {warmup:,}")
    print(f"Measured iterations: {iterations:,}")
    print(f"Total time         : {total_seconds:.4f} seconds")
    print(f"Average latency    : {average_us:.3f} microseconds")
    print(f"P50 latency        : {percentile(durations, 0.50):.3f} microseconds")
    print(f"P95 latency        : {percentile(durations, 0.95):.3f} microseconds")
    print(f"P99 latency        : {percentile(durations, 0.99):.3f} microseconds")
    print(f"Throughput         : {throughput:,.0f} calculations/second")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Benchmark the bond demand-response calculation."
    )
    parser.add_argument("--iterations", type=int, default=10_000)
    parser.add_argument("--warmup", type=int, default=1_000)
    args = parser.parse_args()

    if args.iterations <= 0 or args.warmup < 0:
        parser.error("Iterations must be positive and warm-up cannot be negative.")

    run_benchmark(args.iterations, args.warmup)
