
import json
import sys
from decimal import Decimal, InvalidOperation
from itertools import pairwise
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "sample_data" / "bond_cases.json"

sys.path.insert(0, str(ROOT))

from src.api.main import app

TOLERANCE = Decimal("0.000001")


def decimal_value(value):
    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError(f"Non-finite financial value: {value}")

    return result


def close_enough(a, b):
    return abs(decimal_value(a) - decimal_value(b)) <= TOLERANCE


def validate_response(result, bond, market):
    errors = []

    try:
        dirty = decimal_value(result["dirty_price"])
        accrued = decimal_value(result["accrued_interest"])
        clean = decimal_value(result["clean_price"])
        face_value = decimal_value(bond["face_value"])

        if dirty <= 0:
            errors.append("Dirty price must be positive")

        if clean <= 0:
            errors.append("Clean price must be positive")

        if accrued < 0:
            errors.append("Accrued interest cannot be negative")

        if not close_enough(clean, dirty - accrued):
            errors.append(
                "Clean price != dirty price - accrued interest"
            )

        cash_flows = result["cash_flows"]

        if not cash_flows:
            errors.append("No cash flows returned")
            return errors

        principal_payments = []
        principal_total = Decimal(0)

        for flow in cash_flows:
            year_fraction = decimal_value(flow["year_fraction"])
            coupon = decimal_value(flow["coupon_amount"])
            principal = decimal_value(flow["principal_amount"])
            total = decimal_value(flow["total_amount"])

            if year_fraction <= 0:
                errors.append("Cash-flow year fraction must be positive")

            if coupon < 0 or principal < 0:
                errors.append("Cash-flow amounts cannot be negative")

            if not close_enough(total, coupon + principal):
                errors.append("Cash-flow total amount mismatch")

            principal_total += principal

            if principal > 0:
                principal_payments.append(flow)

        # Principal must equal the original bond face value.
        if not close_enough(principal_total, face_value):
            errors.append(
                f"Principal total {principal_total} "
                f"does not equal face value {face_value}"
            )

        # Bullet bond principal must be paid exactly once.
        if len(principal_payments) != 1:
            errors.append("Principal must be repaid exactly once")
        elif principal_payments[0] != cash_flows[-1]:
            errors.append("Principal must be repaid in final cash flow")

        # Accrual periods must be contiguous.
        for previous, current in pairwise(cash_flows):
            if current["accrual_start"] != previous["accrual_end"]:
                errors.append("Cash-flow accrual periods are not contiguous")
                break

        # Payment dates must be chronological.
        payment_dates = [flow["payment_date"] for flow in cash_flows]

        if payment_dates != sorted(payment_dates):
            errors.append("Payment dates are not chronological")

        # Accrued interest must be zero on coupon dates.
        valuation_date = market["valuation_date"]

        coupon_dates = {
            flow["accrual_end"] for flow in cash_flows
        }

        if valuation_date in coupon_dates and accrued != 0:
            errors.append(
                "Accrued interest must be zero on a coupon date"
            )

        # Risk metrics must be non-negative.
        for metric in (
            "macaulay_duration",
            "modified_duration",
            "convexity",
        ):
            if decimal_value(result[metric]) < 0:
                errors.append(f"{metric} cannot be negative")

    except (KeyError, ValueError, InvalidOperation) as exc:
        errors.append(f"Invalid response data: {exc}")

    return errors


def main():
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    cases = dataset["cases"]

    passed = 0
    failed = 0

    print(f"Dataset version: {dataset['dataset_version']}")
    print(f"Total evaluation cases: {len(cases)}")
    print("-" * 65)

    with TestClient(app) as client:
        for case in cases:
            case_id = case["case_id"]
            bond = case["bond"]
            market = case["market"]

            try:
                response = client.post(
                    "/price",
                    json={
                        "bond": bond,
                        "market": market,
                    },
                )

                if response.status_code != 200:
                    raise AssertionError(
                        f"API returned {response.status_code}: "
                        f"{response.text}"
                    )

                result = response.json()

                errors = validate_response(result, bond, market)

                if errors:
                    failed += 1
                    print(f"FAIL  {case_id}")

                    for error in errors:
                        print(f"      - {error}")
                else:
                    passed += 1
                    print(
                        f"PASS  {case_id} | "
                        f"Dirty: {result['dirty_price']} | "
                        f"Clean: {result['clean_price']}"
                    )

            except (AssertionError, ValueError, KeyError, TypeError) as exc:
                failed += 1
                print(f"FAIL  {case_id} | {exc}")

    print("-" * 65)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total:  {passed + failed}")

    if failed:
        raise SystemExit(1)

    print("ALL EVALUATION INVARIANTS PASSED")


if __name__ == "__main__":
    main()
