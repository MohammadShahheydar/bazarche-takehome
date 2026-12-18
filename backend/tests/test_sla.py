from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path

from app.jalali import jalali_to_gregorian, parse_jalali_tehran
from app.sla import (
    HOLIDAYS,
    add_business_minutes,
    business_hours_between,
    business_minutes_between,
    calendar_payload,
    minutes_left,
)


def _utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)


def test_nowruz_1405_is_21_march_2026() -> None:
    assert jalali_to_gregorian(1405, 1, 1) == date(2026, 3, 21)
    assert len(HOLIDAYS) == 26


def test_business_hours_within_one_day() -> None:
    # Monday 10:00 UTC = 13:30 Tehran, 13:30 UTC = 17:00 Tehran. 3.5h inside the window.
    assert business_hours_between(_utc(2026, 10, 26, 10, 0), _utc(2026, 10, 26, 13, 30)) == 3.5


def test_business_hours_skip_thursday_friday() -> None:
    # Friday 16:00 UTC (19:30 Tehran, already closed and a day off)
    # -> Monday 10:00 UTC (13:30 Tehran).
    # Saturday 8h + Sunday 8h + Monday 09:00–13:30 = 4.5h.
    start = _utc(2026, 10, 23, 16, 0)
    end = _utc(2026, 10, 26, 10, 0)
    assert business_hours_between(start, end) == 20.5


def test_business_hours_empty_interval() -> None:
    t = _utc(2026, 10, 26, 10, 0)
    assert business_hours_between(t, t) == 0.0


def test_holiday_is_not_a_business_day() -> None:
    # 1405/01/01 09:00–17:00 Tehran == 05:30–13:30 UTC.
    start = _utc(2026, 3, 21, 5, 30)
    end = _utc(2026, 3, 21, 13, 30)
    assert business_minutes_between(start, end) == 0


def test_clock_starts_next_open_when_received_off_hours() -> None:
    # Wednesday 18:00 Tehran (14:30 UTC) -> Saturday 10:00 Tehran (06:30 UTC) = 60 min.
    start = _utc(2026, 10, 21, 14, 30)
    end = _utc(2026, 10, 24, 6, 30)
    assert business_minutes_between(start, end) == 60


def test_exactly_two_hours_is_due() -> None:
    # Monday 10:00 Tehran = 06:30 UTC, plus 2h = 08:30 UTC.
    received = _utc(2026, 10, 26, 6, 30)
    due = _utc(2026, 10, 26, 8, 30)
    assert minutes_left(received, due) == 0
    assert minutes_left(received, _utc(2026, 10, 26, 7, 30)) == 60
    assert minutes_left(received, _utc(2026, 10, 26, 9, 30)) == -60


def test_deadline_lands_after_the_weekend() -> None:
    # Thursday 10:00 Tehran. Thursday and Friday are off, so 120 minutes
    # lands at Saturday 11:00 Tehran (07:30 UTC).
    start = _utc(2026, 10, 22, 6, 30)
    deadline = add_business_minutes(start, 120)
    assert deadline == _utc(2026, 10, 24, 7, 30)


def test_shared_calendar_and_cases() -> None:
    root = Path(__file__).resolve().parents[2]
    frontend = json.loads((root / "frontend" / "src" / "calendar.json").read_text(encoding="utf-8"))
    backend = json.loads((root / "backend" / "app" / "calendar.json").read_text(encoding="utf-8"))
    assert frontend == backend == calendar_payload()

    cases = json.loads((root / "frontend" / "src" / "sla.cases.json").read_text(encoding="utf-8"))
    for case in cases:
        start = datetime.fromisoformat(case["start"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(case["end"].replace("Z", "+00:00"))
        assert business_minutes_between(start, end) == case["minutes"]


def test_jalali_timestamp_is_tehran_local() -> None:
    parsed = parse_jalali_tehran("۱۴۰۵/۰۸/۰۴ ۱۱:۳۰")
    assert parsed is not None
    # 1405/08/04 = 2026-10-26, 11:30 Tehran = 08:00 UTC.
    assert parsed == _utc(2026, 10, 26, 8, 0)
