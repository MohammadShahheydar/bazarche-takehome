"""Jalali calendar conversion and Persian/Arabic digit folding.

No third-party dependency. The Gregorian conversion is the standard
arithmetic algorithm used by jalaali (33-year leap cycle).
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone

TEHRAN = timezone(timedelta(hours=3, minutes=30))

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# Official closures for 1405, as given in the brief. Month/day pairs.
HOLIDAYS_1405: tuple[tuple[int, int], ...] = (
    (1, 1), (1, 2), (1, 3), (1, 4), (1, 12), (1, 13), (1, 25),
    (3, 7), (3, 14), (3, 15),
    (4, 5), (4, 6),
    (5, 15), (5, 23), (5, 25),
    (6, 1), (6, 10),
    (8, 24),
    (10, 3), (10, 17),
    (11, 5), (11, 22),
    (12, 10), (12, 20), (12, 21), (12, 29),
)

_JALALI_RE = re.compile(
    r"^(\d{4})[/-](\d{1,2})[/-](\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?$"
)


def fold_digits(text: str) -> str:
    return (text or "").translate(_DIGITS)


def jalali_to_gregorian(jy: int, jm: int, jd: int) -> date:
    """Convert a Jalali date to a Gregorian ``date``."""
    if not 1 <= jm <= 12 or not 1 <= jd <= 31:
        raise ValueError(f"invalid jalali date: {jy}/{jm}/{jd}")
    jy += 1595
    days = -355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
    if jm < 7:
        days += (jm - 1) * 31
    else:
        days += ((jm - 7) * 30) + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = (gy % 4 == 0 and gy % 100 != 0) or (gy % 400 == 0)
    month_lengths = [0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    while gm < 13 and gd > month_lengths[gm]:
        gd -= month_lengths[gm]
        gm += 1
    return date(gy, gm, gd)


def holidays_1405() -> frozenset[date]:
    return frozenset(jalali_to_gregorian(1405, month, day) for month, day in HOLIDAYS_1405)


def parse_jalali_tehran(text: str) -> datetime | None:
    """Parse ``YYYY/MM/DD HH:MM`` as Tehran local time. Returns UTC."""
    folded = fold_digits(text.strip())
    match = _JALALI_RE.match(folded)
    if match is None:
        return None
    year, month, day, hour, minute, second = match.groups()
    # Gregorian ISO dates without an offset also match the numeric pattern.
    if not 1300 <= int(year) <= 1499:
        return None
    if int(month) >= 7 and int(day) > 30:
        raise ValueError("invalid Jalali day for month")
    gregorian = jalali_to_gregorian(int(year), int(month), int(day))
    local = datetime(
        gregorian.year,
        gregorian.month,
        gregorian.day,
        int(hour or 0),
        int(minute or 0),
        int(second or 0),
        tzinfo=TEHRAN,
    )
    return local.astimezone(timezone.utc)
