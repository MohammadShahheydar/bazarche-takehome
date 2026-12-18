"""Business-hours arithmetic for the support SLA.

Support works Saturday–Wednesday, 09:00–17:00 Asia/Tehran (fixed UTC+03:30;
Iran has not observed daylight saving since 2022). Thursday, Friday, and the
official 1405 holidays do not count. Nights outside 09:00–17:00 do not count.
"""
from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta, timezone

from .jalali import TEHRAN, holidays_1405

BUSINESS_START = time(9, 0)
BUSINESS_END = time(17, 0)
# Monday=0 … Sunday=6. Saturday, Sunday, Monday, Tuesday, Wednesday.
BUSINESS_WEEKDAYS = frozenset({5, 6, 0, 1, 2})
SLA_MINUTES = 120

HOLIDAYS: frozenset[date] = holidays_1405()


def is_business_day(day: date) -> bool:
    return day.weekday() in BUSINESS_WEEKDAYS and day not in HOLIDAYS


def business_minutes_between(start: datetime, end: datetime) -> float:
    """Business minutes in the half-open interval ``[start, end)``."""
    if end <= start:
        return 0.0

    start = start.astimezone(TEHRAN)
    end = end.astimezone(TEHRAN)

    total = timedelta(0)
    day = start.date()
    while day <= end.date():
        if is_business_day(day):
            opens = datetime.combine(day, BUSINESS_START, tzinfo=TEHRAN)
            closes = datetime.combine(day, BUSINESS_END, tzinfo=TEHRAN)
            lo = max(opens, start)
            hi = min(closes, end)
            if hi > lo:
                total += hi - lo
        day += timedelta(days=1)

    return total.total_seconds() / 60.0


def business_hours_between(start: datetime, end: datetime) -> float:
    return business_minutes_between(start, end) / 60.0


def minutes_left(received_at: datetime, now: datetime, sla_minutes: int = SLA_MINUTES) -> int:
    """Integer business minutes until the promise breaks.

    ``0`` means the promise breaks at this instant (already urgent).
    Negative means overdue by that many business minutes.
    """
    elapsed = math.floor(business_minutes_between(received_at, now) + 1e-6)
    return sla_minutes - elapsed


def add_business_minutes(start: datetime, minutes: int) -> datetime:
    """Instant when ``minutes`` business minutes have elapsed after ``start``."""
    if minutes <= 0:
        return start.astimezone(timezone.utc)
    remaining = float(minutes)
    cursor = start.astimezone(TEHRAN)
    for _ in range(400):
        day = cursor.date()
        if is_business_day(day):
            opens = datetime.combine(day, BUSINESS_START, tzinfo=TEHRAN)
            closes = datetime.combine(day, BUSINESS_END, tzinfo=TEHRAN)
            if cursor < opens:
                cursor = opens
            if opens <= cursor < closes:
                available = (closes - cursor).total_seconds() / 60.0
                if remaining <= available + 1e-9:
                    return (cursor + timedelta(minutes=remaining)).astimezone(timezone.utc)
                remaining -= available
                cursor = closes
        cursor = datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=TEHRAN)
    raise RuntimeError("could not place SLA deadline within 400 days")


def calendar_payload() -> dict:
    """Rules the dashboard needs to keep the countdown live without more requests."""
    return {
        "utcOffsetMinutes": 210,
        "openHour": BUSINESS_START.hour,
        "closeHour": BUSINESS_END.hour,
        "weekdays": sorted(BUSINESS_WEEKDAYS),
        "slaMinutes": SLA_MINUTES,
        "holidays": sorted(day.isoformat() for day in HOLIDAYS),
    }
