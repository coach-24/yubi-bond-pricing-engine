from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum


class BusinessDayConvention(str, Enum):
    FOLLOWING = "FOLLOWING"
    MODIFIED_FOLLOWING = "MODIFIED_FOLLOWING"
    PRECEDING = "PRECEDING"


@dataclass(frozen=True)
class HolidayCalendar:
    holidays: frozenset[date] = field(default_factory=frozenset)
    weekend_days: frozenset[int] = field(default_factory=lambda: frozenset({5, 6}))

    def __post_init__(self):
        if not all(isinstance(day, date) for day in self.holidays):
            raise ValueError("All holidays must be dates.")

        if not all(
            isinstance(day, int) and not isinstance(day, bool) and 0 <= day <= 6
            for day in self.weekend_days
        ):
            raise ValueError("Weekend days must be integers from 0 to 6.")

    def is_business_day(self, current_date: date) -> bool:
        return (
            current_date.weekday() not in self.weekend_days
            and current_date not in self.holidays
        )


def adjust_business_day(
    payment_date: date,
    convention: BusinessDayConvention,
    calendar: HolidayCalendar,
) -> date:
    """Adjust a date according to a business-day convention."""

    if not isinstance(payment_date, date):
        raise TypeError("Payment date must be a date.")

    if not isinstance(convention, BusinessDayConvention):
        raise TypeError("Unsupported business-day convention.")

    if not isinstance(calendar, HolidayCalendar):
        raise TypeError("A valid holiday calendar is required.")

    if calendar.is_business_day(payment_date):
        return payment_date

    if convention == BusinessDayConvention.PRECEDING:
        direction = -1
    else:
        direction = 1

    adjusted_date = payment_date

    while not calendar.is_business_day(adjusted_date):
        adjusted_date += timedelta(days=direction)

    if convention == BusinessDayConvention.MODIFIED_FOLLOWING and (
        adjusted_date.month != payment_date.month
        or adjusted_date.year != payment_date.year
    ):
        adjusted_date = payment_date

        while not calendar.is_business_day(adjusted_date):
            adjusted_date -= timedelta(days=1)

    return adjusted_date


def add_business_days(
    start_date: date,
    number_of_days: int,
    calendar: HolidayCalendar,
) -> date:
    """Move forward or backward by a number of business days."""

    if not isinstance(start_date, date):
        raise TypeError("Start date must be a date.")

    if not isinstance(number_of_days, int) or isinstance(number_of_days, bool):
        raise TypeError("Number of days must be an integer.")

    if not isinstance(calendar, HolidayCalendar):
        raise TypeError("A valid holiday calendar is required.")

    if number_of_days == 0:
        return start_date

    direction = 1 if number_of_days > 0 else -1
    remaining = abs(number_of_days)
    current_date = start_date

    while remaining:
        current_date += timedelta(days=direction)

        if calendar.is_business_day(current_date):
            remaining -= 1

    return current_date
