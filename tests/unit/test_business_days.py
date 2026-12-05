from datetime import date

import pytest

from src.conventions.business_days import (
    BusinessDayConvention,
    HolidayCalendar,
    add_business_days,
    adjust_business_day,
)


@pytest.fixture
def calendar():
    return HolidayCalendar(
        holidays=frozenset(
            {
                date(2025, 1, 1),
                date(2025, 1, 26),
            }
        )
    )


def test_following_adjustment(calendar):
    result = adjust_business_day(
        date(2025, 1, 25),
        BusinessDayConvention.FOLLOWING,
        calendar,
    )
    assert result == date(2025, 1, 27)


def test_preceding_adjustment(calendar):
    result = adjust_business_day(
        date(2025, 1, 26),
        BusinessDayConvention.PRECEDING,
        calendar,
    )
    assert result == date(2025, 1, 24)


def test_modified_following_stays_in_month(calendar):
    result = adjust_business_day(
        date(2026, 1, 31),
        BusinessDayConvention.MODIFIED_FOLLOWING,
        calendar,
    )
    assert result == date(2026, 1, 30)


def test_following_crosses_into_next_month(calendar):
    result = adjust_business_day(
        date(2026, 1, 31),
        BusinessDayConvention.FOLLOWING,
        calendar,
    )
    assert result == date(2026, 2, 2)


def test_business_day_remains_unchanged(calendar):
    payment_date = date(2025, 1, 28)

    result = adjust_business_day(
        payment_date,
        BusinessDayConvention.FOLLOWING,
        calendar,
    )

    assert result == payment_date


def test_holiday_is_not_business_day(calendar):
    assert not calendar.is_business_day(date(2025, 1, 1))


def test_add_business_days(calendar):
    result = add_business_days(
        date(2024, 12, 31),
        2,
        calendar,
    )
    assert result == date(2025, 1, 3)


def test_subtract_business_days(calendar):
    result = add_business_days(
        date(2025, 1, 6),
        -2,
        calendar,
    )
    assert result == date(2025, 1, 2)


def test_zero_business_days(calendar):
    start = date(2025, 1, 6)
    assert add_business_days(start, 0, calendar) == start


def test_invalid_convention(calendar):
    with pytest.raises(TypeError):
        adjust_business_day(
            date(2025, 1, 25),
            "INVALID",
            calendar,
        )


def test_invalid_weekend_days():
    with pytest.raises(ValueError):
        HolidayCalendar(weekend_days=frozenset({7}))
