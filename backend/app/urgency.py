"""Urgency rule for the support dashboard."""
from __future__ import annotations

from datetime import datetime

import pandas as pd

from .sla import minutes_left


def _as_datetime(value: datetime) -> datetime:
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    return value


def is_urgent(
    high_severity: bool,
    received_at: datetime | None,
    answered_at: datetime | None,
    now: datetime,
    sla_minutes: int = 120,
) -> bool:
    """Urgent when the issue is high severity, still unanswered at ``now``,
    and at least ``sla_minutes`` business minutes have passed.

    Exactly ``sla_minutes`` already counts as urgent (``minutes_left`` is 0).
    ``severity_hint`` is intentionally not an input.
    """
    if not high_severity:
        return False
    if received_at is None or pd.isna(received_at):
        return False
    if answered_at is not None and not pd.isna(answered_at) and _as_datetime(answered_at) <= now:
        return False
    return minutes_left(_as_datetime(received_at), now, sla_minutes) <= 0
