import argparse
import math
import platform
import statistics
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient

from src.api.main import app

PAYLOAD = {
    "bond": {
        "bond_id": "BENCHMARK-001",
        "face_value": "1000",
        "annual_coupon_rate": "0.08",
        "issue_date": "2023-01-01",
        "maturity_date": "2025-01-01",
        "coupon_frequency": 1,
        "day_count_convention": "ACT/365F",
    },
    "market": {
        "valuation_date": "2024-01-01",
        "annual_yield": "0.07",
        "compounding_frequency": 2,
    },
}


def percentile(values, percent):
    ordered = sorted(values)
    index = max(0, math.ceil(percent * len(ordered)) - 1)
    return ordered[index] / 1_000


def run_benchmark(iterations, warmup):
    durations = []

    with TestClient(app) as client:
        for _ in range(warmup):
            response = client.post("/price", json=PAYLOAD)
            if response.status_code != 200:
                raise RuntimeError(
                    f"Warm-up failed: {response.status_code} {response.text}"
                )

        total_start = time.perf_counter()

        for _ in range(iterations):
            start = time.perf_counter_ns()
            response = client.post("/price", json=PAYLOAD)
            elapsed = time.perf_counter_ns() - start

            if response.status_code != 200:
                raise RuntimeError(
                    f"Pricing request failed: {response.status_code} {response.text}"
                )

            durations.append(elapsed)

        total_seconds = time.perf_counter() - total_start

    print("\nFULL BOND-PRICING API BENCHMARK")
    print("--------------------------------")
    print(f"Python version     : {platform.python_version()}")
    print(f"Platform           : {platform.platform()}")
    print(f"Warm-up requests   : {warmup:,}")
    print(f"Measured requests  : {iterations:,}")
    print(f"Total time         : {total_seconds:.4f} seconds")
    print(f"Average latency    : {statistics.mean(durations) / 1_000:.3f} µs")
    print(f"P50 latency        : {percentile(durations, 0.50):.3f} µs")
    print(f"P95 latency        : {percentile(durations, 0.95):.3f} µs")
    print(f"P99 latency        : {percentile(durations, 0.99):.3f} µs")
    print(f"Throughput         : {iterations / total_seconds:,.2f} requests/sec")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=1000)
    parser.add_argument("--warmup", type=int, default=100)
    args = parser.parse_args()

    if args.iterations <= 0 or args.warmup < 0:
        parser.error("Iterations must be positive and warm-up cannot be negative.")

    run_benchmark(args.iterations, args.warmup)
