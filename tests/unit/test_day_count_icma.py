from datetime import date
from decimal import Decimal

import pytest

from src.conventions.day_count import (
    DayCountConvention,
    ReferencePeriod,
    year_fraction,
)


def test_regular_semiannual_icma():
    result = year_fraction(
        date(2025, 1, 1),
        date(2025, 7, 1),
        DayCountConvention.ACT_ACT_ICMA,
        (ReferencePeriod(date(2025, 1, 1), date(2025, 7, 1)),),
        2,
    )

    assert result == Decimal("0.5")


def test_short_first_stub_icma():
    result = year_fraction(
        date(2025, 3, 1),
        date(2025, 7, 1),
        DayCountConvention.ACT_ACT_ICMA,
        (ReferencePeriod(date(2025, 1, 1), date(2025, 7, 1)),),
        2,
    )

    assert result == Decimal(122) / (Decimal(181) * 2)


def test_long_stub_spanning_two_reference_periods():
    result = year_fraction(
        date(2024, 10, 1),
        date(2025, 7, 1),
        DayCountConvention.ACT_ACT_ICMA,
        (
            ReferencePeriod(date(2024, 7, 1), date(2025, 1, 1)),
            ReferencePeriod(date(2025, 1, 1), date(2025, 7, 1)),
        ),
        2,
    )

    expected = Decimal(92) / (Decimal(184) * 2) + Decimal(181) / (Decimal(181) * 2)

    assert result == expected


def test_icma_requires_reference_periods():
    with pytest.raises(ValueError, match="reference periods"):
        year_fraction(
            date(2025, 1, 1),
            date(2025, 7, 1),
            DayCountConvention.ACT_ACT_ICMA,
        )


def test_icma_rejects_zero_frequency():
    with pytest.raises(ValueError, match="must be positive"):
        year_fraction(
            date(2025, 1, 1),
            date(2025, 7, 1),
            DayCountConvention.ACT_ACT_ICMA,
            (ReferencePeriod(date(2025, 1, 1), date(2025, 7, 1)),),
            0,
        )


def test_icma_rejects_incomplete_reference_periods():
    with pytest.raises(ValueError, match="continuously cover"):
        year_fraction(
            date(2025, 1, 1),
            date(2025, 7, 1),
            DayCountConvention.ACT_ACT_ICMA,
            (ReferencePeriod(date(2025, 2, 1), date(2025, 7, 1)),),
            2,
        )


def test_icma_rejects_overlapping_reference_periods():
    with pytest.raises(ValueError, match="overlap"):
        year_fraction(
            date(2025, 1, 1),
            date(2025, 7, 1),
            DayCountConvention.ACT_ACT_ICMA,
            (
                ReferencePeriod(date(2025, 1, 1), date(2025, 4, 1)),
                ReferencePeriod(date(2025, 3, 1), date(2025, 7, 1)),
            ),
            2,
        )


def test_icma_rejects_non_integer_frequency():
    with pytest.raises(TypeError, match="must be an integer"):
        year_fraction(
            date(2025, 1, 1),
            date(2025, 7, 1),
            DayCountConvention.ACT_ACT_ICMA,
            (ReferencePeriod(date(2025, 1, 1), date(2025, 7, 1)),),
            2.5,
        )


def test_icma_rejects_boolean_frequency():
    with pytest.raises(TypeError, match="must be an integer"):
        year_fraction(
            date(2025, 1, 1),
            date(2025, 7, 1),
            DayCountConvention.ACT_ACT_ICMA,
            (ReferencePeriod(date(2025, 1, 1), date(2025, 7, 1)),),
            True,
        )


def test_icma_across_leap_year_reference_period():
    result = year_fraction(
        date(2024, 1, 1),
        date(2024, 7, 1),
        DayCountConvention.ACT_ACT_ICMA,
        (ReferencePeriod(date(2024, 1, 1), date(2024, 7, 1)),),
        2,
    )

    assert result == Decimal("0.5")
