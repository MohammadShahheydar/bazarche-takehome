"""Order reference extraction."""
from __future__ import annotations

import re

from .jalali import fold_digits

# Customers write BZ-48219, bz-77310, BZ-۴۹۵۴۷۴, or "BZ 48219".
ORDER_REF_PATTERN = re.compile(r"BZ[\s\-–—]+([0-9]+)", re.IGNORECASE)


def find_order_ref(text: str | None) -> str | None:
    """Return the first ``BZ-<digits>`` reference, with a Latin prefix and digits."""
    if not text:
        return None
    match = ORDER_REF_PATTERN.search(fold_digits(str(text)))
    if match is None:
        return None
    return f"BZ-{match.group(1)}"


def extract_order_ref(order_ref: str | None, body: str | None) -> str | None:
    """Prefer the explicit ``order_ref`` field; fall back to scanning the body."""
    return find_order_ref(order_ref) or find_order_ref(body)
