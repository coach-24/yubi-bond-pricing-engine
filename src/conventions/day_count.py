from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import Enum


class DayCountConvention(str, Enum):
    ACT_360 = "ACT/360"
    ACT_365F = "ACT/365F"
    ACT_ACT_ISDA = "ACT/ACT ISDA"
    ACT_ACT_ICMA = "ACT/ACT ICMA"
    THIRTY_E_360 = "30E/360"
    THIRTY_360_US = "30/360 US"


@dataclass(frozen=True)
class ReferencePeriod:
    """A regular or quasi-coupon reference period for ACT/ACT ICMA."""

    start: date
    end: date

    def __post_init__(self):
        if self.end <= self.start:
            raise ValueError("Reference period end must be after its start.")


def _actual_actual_isda(start: date, end: date) -> Decimal:
    """Calculate ACT/ACT ISDA by splitting across calendar years."""
    total = Decimal(0)
    current = start

    while current < end:
        next_year = date(current.year + 1, 1, 1)
        period_end = min(end, next_year)

        days = (period_end - current).days
        denominator = 366 if _is_leap_year(current.year) else 365

        total += Decimal(days) / Decimal(denominator)
        current = period_end

    return total


def _actual_actual_icma(
    start: date,
    end: date,
    reference_periods: tuple[ReferencePeriod, ...],
    frequency: int,
) -> Decimal:
    """
    Calculate ACT/ACT ICMA using one or more quasi-coupon periods.

    Each overlapping portion contributes:
        actual overlapping days / (reference period days * frequency)

    Reference periods must continuously cover the accrual interval.
    """
    if not reference_periods:
        raise ValueError("ICMA requires at least one reference period.")

    if isinstance(frequency, bool) or not isinstance(frequency, int):
        raise TypeError("ICMA frequency must be an integer.")

    if frequency <= 0:
        raise ValueError("ICMA frequency must be positive.")

    periods = tuple(reference_periods)

    previous_end = None
    for period in periods:
        if not isinstance(period, ReferencePeriod):
            raise TypeError("All reference periods must be ReferencePeriod objects.")

        if previous_end is not None and period.start < previous_end:
            raise ValueError("Reference periods cannot overlap or be unordered.")

        previous_end = period.end

    total = Decimal(0)
    cursor = start

    for period in periods:
        if period.end <= cursor:
            continue

        if period.start > cursor:
            raise ValueError(
                "Reference periods do not continuously cover accrual dates."
            )

        overlap_start = max(start, period.start)
        overlap_end = min(end, period.end)

        if overlap_end <= overlap_start:
            continue

        actual_days = (overlap_end - overlap_start).days
        reference_days = (period.end - period.start).days

        total += Decimal(actual_days) / (Decimal(reference_days) * Decimal(frequency))

        cursor = overlap_end

        if cursor == end:
            break

    if cursor != end:
        raise ValueError(
            "Reference periods do not cover the complete accrual interval."
        )

    return total


def _is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def _thirty_e_360(start: date, end: date) -> Decimal:
    d1 = min(start.day, 30)
    d2 = min(end.day, 30)

    days = 360 * (end.year - start.year) + 30 * (end.month - start.month) + d2 - d1
    return Decimal(days) / Decimal(360)


def _thirty_360_us(start: date, end: date) -> Decimal:
    d1 = start.day
    d2 = end.day

    start_is_feb_eom = start.month == 2 and (start + timedelta(days=1)).month != 2
    end_is_feb_eom = end.month == 2 and (end + timedelta(days=1)).month != 2

    if start_is_feb_eom:
        d1 = 30

    if end_is_feb_eom and start_is_feb_eom:
        d2 = 30

    if d1 == 31:
        d1 = 30

    if d2 == 31 and d1 >= 30:
        d2 = 30

    days = 360 * (end.year - start.year) + 30 * (end.month - start.month) + d2 - d1
    return Decimal(days) / Decimal(360)


def year_fraction(
    start: date,
    end: date,
    convention: DayCountConvention,
    reference_periods: tuple[ReferencePeriod, ...] | None = None,
    frequency: int | None = None,
) -> Decimal:
    """
    Calculate the year fraction between two dates.

    ACT/ACT ICMA requires reference periods and coupon frequency.
    Other conventions retain their existing calculation behaviour.
    """
    if end < start:
        raise ValueError("End date cannot be earlier than start date.")

    if start == end:
        return Decimal(0)

    if convention == DayCountConvention.ACT_360:
        return Decimal((end - start).days) / Decimal(360)

    if convention == DayCountConvention.ACT_365F:
        return Decimal((end - start).days) / Decimal(365)

    if convention == DayCountConvention.ACT_ACT_ISDA:
        return _actual_actual_isda(start, end)

    if convention == DayCountConvention.ACT_ACT_ICMA:
        if reference_periods is None or frequency is None:
            raise ValueError("ACT/ACT ICMA requires reference periods and frequency.")

        return _actual_actual_icma(
            start,
            end,
            reference_periods,
            frequency,
        )

    if convention == DayCountConvention.THIRTY_E_360:
        return _thirty_e_360(start, end)

    if convention == DayCountConvention.THIRTY_360_US:
        return _thirty_360_us(start, end)

    raise ValueError(f"Unsupported day-count convention: {convention}")
