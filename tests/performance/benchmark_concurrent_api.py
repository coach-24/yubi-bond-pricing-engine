import argparse
import asyncio
import math
import statistics
import time

import httpx

URL = "http://127.0.0.1:8000/price"

PAYLOAD = {
    "bond": {
        "bond_id": "LOAD-TEST-001",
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
    return ordered[index] / 1_000_000


async def run_benchmark(requests, concurrency, warmup):
    limits = httpx.Limits(
        max_connections=concurrency,
        max_keepalive_connections=concurrency,
    )

    timeout = httpx.Timeout(30.0)

    async with httpx.AsyncClient(
        limits=limits,
        timeout=timeout,
    ) as client:
        # Confirm the server is available.
        try:
            health = await client.get("http://127.0.0.1:8000/health")
            health.raise_for_status()
        except httpx.HTTPError as exc:
            raise RuntimeError("API server unavailable. Start Uvicorn first.") from exc

        # Warm-up requests.
        for _ in range(warmup):
            response = await client.post(URL, json=PAYLOAD)
            response.raise_for_status()

        semaphore = asyncio.Semaphore(concurrency)
        durations = []
        failures = []

        async def send_request():
            async with semaphore:
                start = time.perf_counter_ns()

                try:
                    response = await client.post(URL, json=PAYLOAD)
                    elapsed = time.perf_counter_ns() - start

                    if response.status_code != 200:
                        failures.append(f"HTTP {response.status_code}: {response.text}")
                        return

                    durations.append(elapsed)

                except httpx.HTTPError as exc:
                    failures.append(str(exc))

        total_start = time.perf_counter()

        await asyncio.gather(*(send_request() for _ in range(requests)))

        total_seconds = time.perf_counter() - total_start

    successful = len(durations)

    print("\nCONCURRENT BOND-PRICING API BENCHMARK")
    print("--------------------------------------")
    print(f"Total requests      : {requests:,}")
    print(f"Concurrency         : {concurrency}")
    print(f"Warm-up requests    : {warmup}")
    print(f"Successful requests : {successful:,}")
    print(f"Failed requests     : {len(failures):,}")
    print(f"Total time          : {total_seconds:.4f} seconds")

    if successful:
        print(f"Average latency     : {statistics.mean(durations) / 1_000_000:.3f} ms")
        print(f"P50 latency         : {percentile(durations, 0.50):.3f} ms")
        print(f"P95 latency         : {percentile(durations, 0.95):.3f} ms")
        print(f"P99 latency         : {percentile(durations, 0.99):.3f} ms")
        print(f"Throughput          : {successful / total_seconds:,.2f} requests/sec")

    if failures:
        print("\nFirst failure:")
        print(failures[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--requests", type=int, default=1000)
    parser.add_argument("--concurrency", type=int, default=10)
    parser.add_argument("--warmup", type=int, default=50)
    args = parser.parse_args()

    if args.requests <= 0 or args.concurrency <= 0 or args.warmup < 0:
        parser.error(
            "Requests and concurrency must be positive; warm-up cannot be negative."
        )

    asyncio.run(
        run_benchmark(
            args.requests,
            args.concurrency,
            args.warmup,
        )
    )
