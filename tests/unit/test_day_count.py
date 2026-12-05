from datetime import date
from decimal import Decimal

import pytest

from src.conventions.day_count import DayCountConvention, year_fraction


def test_act_360():
    result = year_fraction(
        date(2024, 1, 1), date(2024, 2, 1), DayCountConvention.ACT_360
    )
    assert result == Decimal(31) / Decimal(360)


def test_act_365_fixed():
    result = year_fraction(
        date(2024, 1, 1), date(2024, 2, 1), DayCountConvention.ACT_365F
    )
    assert result == Decimal(31) / Decimal(365)


def test_act_act_isda_across_leap_year():
    result = year_fraction(
        date(2023, 7, 1), date(2024, 7, 1), DayCountConvention.ACT_ACT_ISDA
    )
    expected = Decimal(184) / Decimal(365) + Decimal(182) / Decimal(366)
    assert result == expected


def test_30e_360():
    result = year_fraction(
        date(2024, 1, 31), date(2024, 2, 28), DayCountConvention.THIRTY_E_360
    )
    assert result == Decimal(28) / Decimal(360)


def test_30_360_us():
    result = year_fraction(
        date(2024, 1, 31), date(2024, 2, 28), DayCountConvention.THIRTY_360_US
    )
    assert result == Decimal(28) / Decimal(360)


def test_30_360_us_february_end_of_month():
    result = year_fraction(
        date(2024, 2, 29), date(2024, 3, 31), DayCountConvention.THIRTY_360_US
    )
    assert result == Decimal(30) / Decimal(360)


def test_same_date_returns_zero():
    result = year_fraction(
        date(2024, 1, 1), date(2024, 1, 1), DayCountConvention.ACT_360
    )
    assert result == Decimal(0)


def test_end_date_before_start_date_raises_error():
    with pytest.raises(ValueError):
        year_fraction(date(2024, 2, 1), date(2024, 1, 1), DayCountConvention.ACT_360)
