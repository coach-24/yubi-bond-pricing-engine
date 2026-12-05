from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum, IntEnum

from src.conventions.business_days import (
    BusinessDayConvention,
    HolidayCalendar,
    add_business_days,
    adjust_business_day,
)
from src.conventions.day_count import (
    DayCountConvention,
    ReferencePeriod,
    year_fraction,
)


class CouponFrequency(IntEnum):
    ANNUAL = 1
    SEMIANNUAL = 2
    QUARTERLY = 4
    MONTHLY = 12


class StubConvention(str, Enum):
    SHORT_FIRST = "SHORT_FIRST"
    LONG_FIRST = "LONG_FIRST"
    SHORT_LAST = "SHORT_LAST"
    LONG_LAST = "LONG_LAST"


@dataclass(frozen=True)
class CashFlow:
    accrual_start: date
    accrual_end: date
    payment_date: date
    year_fraction: Decimal
    coupon_amount: Decimal
    principal_amount: Decimal
    reference_periods: tuple[ReferencePeriod, ...] = ()
    coupon_frequency: int | None = None

    @property
    def total_amount(self) -> Decimal:
        return self.coupon_amount + self.principal_amount


def _add_months(
    current_date: date,
    months: int,
    preserve_eom: bool = True,
) -> date:
    """Add calendar months while preserving end-of-month dates."""
    month_index = current_date.year * 12 + current_date.month - 1 + months
    year, month_zero_based = divmod(month_index, 12)
    month = month_zero_based + 1

    last_day = monthrange(year, month)[1]

    if (
        preserve_eom
        and current_date.day == monthrange(current_date.year, current_date.month)[1]
    ):
        day = last_day
    else:
        day = min(current_date.day, last_day)

    return date(year, month, day)


def _backward_schedule(
    issue_date: date,
    maturity_date: date,
    months_per_period: int,
    preserve_eom: bool,
) -> list[date]:
    """Build a schedule anchored consistently at maturity."""
    dates = [maturity_date]
    period_index = 1

    while True:
        previous_date = _add_months(
            maturity_date,
            -period_index * months_per_period,
            preserve_eom,
        )

        if previous_date <= issue_date:
            break

        dates.append(previous_date)
        period_index += 1

    return [issue_date] + list(reversed(dates))


def _forward_schedule(
    issue_date: date,
    maturity_date: date,
    months_per_period: int,
    preserve_eom: bool,
) -> list[date]:
    """Build a schedule anchored consistently at the issue date."""
    dates = [issue_date]
    period_index = 1

    while True:
        next_date = _add_months(
            issue_date,
            period_index * months_per_period,
            preserve_eom,
        )

        if next_date >= maturity_date:
            dates.append(maturity_date)
            break

        dates.append(next_date)
        period_index += 1

    return dates


def _build_schedule(
    issue_date: date,
    maturity_date: date,
    months_per_period: int,
    preserve_eom: bool,
    stub_convention: StubConvention,
) -> list[date]:

    if stub_convention in (
        StubConvention.SHORT_FIRST,
        StubConvention.LONG_FIRST,
    ):
        dates = _backward_schedule(
            issue_date,
            maturity_date,
            months_per_period,
            preserve_eom,
        )

        first_period_is_stub = (
            len(dates) >= 3
            and _add_months(
                issue_date,
                months_per_period,
                preserve_eom,
            )
            != dates[1]
        )

        if stub_convention == StubConvention.LONG_FIRST and first_period_is_stub:
            dates.pop(1)

    else:
        dates = _forward_schedule(
            issue_date,
            maturity_date,
            months_per_period,
            preserve_eom,
        )

        final_period_is_stub = (
            len(dates) >= 3
            and _add_months(
                dates[-2],
                months_per_period,
                preserve_eom,
            )
            != maturity_date
        )

        if stub_convention == StubConvention.LONG_LAST and final_period_is_stub:
            dates.pop(-2)

    return dates


def _reference_periods_for_accrual(
    accrual_start: date,
    accrual_end: date,
    anchor_date: date,
    months_per_period: int,
    preserve_eom: bool,
    anchor_direction: str,
) -> tuple[ReferencePeriod, ...]:
    """
    Generate regular or quasi-coupon reference periods covering
    an accrual interval.

    Backward anchoring is used for first-stub schedules.
    Forward anchoring is used for last-stub schedules.
    """
    if anchor_direction == "backward":
        boundaries = [anchor_date]
        period_index = 1

        while True:
            boundary = _add_months(
                anchor_date,
                -period_index * months_per_period,
                preserve_eom,
            )

            boundaries.append(boundary)
            period_index += 1

            if boundary <= accrual_start:
                break

        boundaries.reverse()

    elif anchor_direction == "forward":
        boundaries = [anchor_date]
        period_index = 1

        while True:
            boundary = _add_months(
                anchor_date,
                period_index * months_per_period,
                preserve_eom,
            )

            boundaries.append(boundary)
            period_index += 1

            if boundary >= accrual_end:
                break

    periods = []

    for index in range(1, len(boundaries)):
        period_start = boundaries[index - 1]
        period_end = boundaries[index]

        if period_end <= accrual_start:
            continue

        if period_start >= accrual_end:
            continue

        periods.append(
            ReferencePeriod(
                start=period_start,
                end=period_end,
            )
        )

    if not periods:
        raise ValueError("Unable to generate reference periods for accrual.")

    return tuple(periods)


def generate_cash_flows(
    issue_date: date,
    maturity_date: date,
    face_value: Decimal,
    annual_coupon_rate: Decimal,
    frequency: CouponFrequency,
    convention: DayCountConvention,
    preserve_eom: bool = True,
    stub_convention: StubConvention = StubConvention.SHORT_FIRST,
    business_day_convention: BusinessDayConvention | None = None,
    holiday_calendar: HolidayCalendar | None = None,
    payment_lag_business_days: int = 0,
) -> list[CashFlow]:
    """
    Generate coupon cash flows with configurable stub periods,
    ICMA reference periods, business-day adjustments and payment lags.
    """
    if maturity_date <= issue_date:
        raise ValueError("Maturity date must be after issue date.")

    if face_value <= 0:
        raise ValueError("Face value must be positive.")

    if annual_coupon_rate < 0:
        raise ValueError("Coupon rate cannot be negative.")

    if not isinstance(frequency, CouponFrequency):
        raise TypeError("Unsupported coupon frequency.")

    if not isinstance(stub_convention, StubConvention):
        raise TypeError("Unsupported stub convention.")

    if business_day_convention is not None and not isinstance(
        business_day_convention, BusinessDayConvention
    ):
        raise ValueError("Unsupported business-day convention.")

    if holiday_calendar is not None and not isinstance(
        holiday_calendar, HolidayCalendar
    ):
        raise ValueError("Unsupported holiday calendar.")

    if (
        not isinstance(payment_lag_business_days, int)
        or isinstance(payment_lag_business_days, bool)
        or payment_lag_business_days < 0
    ):
        raise ValueError("Payment lag must be a non-negative integer.")

    if business_day_convention is not None and holiday_calendar is None:
        raise ValueError("A holiday calendar is required for business-day adjustment.")

    if payment_lag_business_days > 0 and holiday_calendar is None:
        raise ValueError("A holiday calendar is required for payment lag.")

    months_per_period = 12 // int(frequency)

    schedule_preserve_eom = (
        preserve_eom
        and issue_date.day
        == monthrange(
            issue_date.year,
            issue_date.month,
        )[1]
    )

    schedule_dates = _build_schedule(
        issue_date,
        maturity_date,
        months_per_period,
        schedule_preserve_eom,
        stub_convention,
    )
    # First stubs use maturity-anchored reference periods.
    if stub_convention in (
        StubConvention.SHORT_FIRST,
        StubConvention.LONG_FIRST,
    ):
        anchor_date = maturity_date
        anchor_direction = "backward"
    else:
        anchor_date = issue_date
        anchor_direction = "forward"

    cash_flows = []

    for index in range(1, len(schedule_dates)):
        accrual_start = schedule_dates[index - 1]
        accrual_end = schedule_dates[index]

        if convention == DayCountConvention.ACT_ACT_ICMA:
            reference_periods = _reference_periods_for_accrual(
                accrual_start=accrual_start,
                accrual_end=accrual_end,
                anchor_date=anchor_date,
                months_per_period=months_per_period,
                preserve_eom=schedule_preserve_eom,
                anchor_direction=anchor_direction,
            )

            fraction = year_fraction(
                accrual_start,
                accrual_end,
                convention,
                reference_periods=reference_periods,
                frequency=int(frequency),
            )
        else:
            fraction = year_fraction(
                accrual_start,
                accrual_end,
                convention,
            )

        coupon = face_value * annual_coupon_rate * fraction

        principal = face_value if accrual_end == maturity_date else Decimal(0)

        payment_date = accrual_end

        if business_day_convention is not None:
            if holiday_calendar is None:
                raise ValueError(
                    "A holiday calendar is required for business-day adjustment."
                )

            payment_date = adjust_business_day(
                payment_date,
                business_day_convention,
                holiday_calendar,
            )

        if payment_lag_business_days > 0:
            if holiday_calendar is None:
                raise ValueError("A holiday calendar is required for payment lag.")

            payment_date = add_business_days(
                payment_date,
                payment_lag_business_days,
                holiday_calendar,
            )

        cash_flows.append(
            CashFlow(
                accrual_start=accrual_start,
                accrual_end=accrual_end,
                payment_date=payment_date,
                year_fraction=fraction,
                coupon_amount=coupon,
                principal_amount=principal,
                reference_periods=(
                    reference_periods
                    if convention == DayCountConvention.ACT_ACT_ICMA
                    else ()
                ),
                coupon_frequency=(
                    int(frequency)
                    if convention == DayCountConvention.ACT_ACT_ICMA
                    else None
                ),
            )
        )

    return cash_flows
