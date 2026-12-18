"""Filter and paginate one stored analysis for the messages table.

Category labels match the Persian names shown in the dashboard so a search
for «حساب» still finds account messages whose text never uses that word.
The time column filters on the Tehran calendar day, the same day the table shows.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any

TEHRAN = timezone(timedelta(hours=3, minutes=30))

CATEGORY_LABELS: dict[str, str] = {
    "delivery": "ارسال",
    "payment": "پرداخت",
    "refund": "بازپرداخت",
    "product_quality": "کیفیت کالا",
    "account": "حساب کاربری",
    "other": "سایر",
}

_TEXT_FIELDS = ("message_id", "customer_id", "order_ref", "subject", "body")


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _haystack(message: dict[str, Any]) -> str:
    category = _text(message.get("category"))
    parts = [_text(message.get(field)) for field in _TEXT_FIELDS]
    parts.append(category)
    parts.append(CATEGORY_LABELS.get(category, ""))
    return "\n".join(part for part in parts if part).casefold()


def _contains(value: Any, needle: str) -> bool:
    return not needle or needle in _text(value).casefold()


def _tehran_day(value: Any) -> str | None:
    text = _text(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(TEHRAN).date().isoformat()


def _matches(
    message: dict[str, Any],
    needle: str,
    message_id: str,
    order_ref: str,
    subject: str,
    body: str,
    category: str | None,
    classification_source: str | None,
    counting: str | None,
    channel: str | None,
    received_from: str | None,
    received_to: str | None,
) -> bool:
    if not _contains(message.get("message_id"), message_id):
        return False
    if not _contains(message.get("order_ref"), order_ref):
        return False
    if not _contains(message.get("subject"), subject):
        return False
    if not _contains(message.get("body"), body):
        return False
    if category and message.get("category") != category:
        return False
    if classification_source and message.get("classification_source") != classification_source:
        return False
    if channel and message.get("channel") != channel:
        return False
    is_duplicate = bool(message.get("duplicate_of"))
    if counting == "unique" and is_duplicate:
        return False
    if counting == "duplicate" and not is_duplicate:
        return False
    if received_from or received_to:
        day = _tehran_day(message.get("received_at"))
        if day is None or (received_from and day < received_from) or (received_to and day > received_to):
            return False
    return not needle or needle in _haystack(message)


def page_messages(
    messages: list[dict[str, Any]],
    *,
    q: str = "",
    message_id: str = "",
    order_ref: str = "",
    subject: str = "",
    body: str = "",
    category: str | None = None,
    classification_source: str | None = None,
    counting: str | None = None,
    channel: str | None = None,
    received_from: str | None = None,
    received_to: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    """Return one page, preserving analysis order. Page numbers are 1-based."""
    if page < 1:
        raise ValueError("page must be at least 1")
    if page_size < 1 or page_size > 100:
        raise ValueError("page_size must be between 1 and 100")

    needle = q.strip().casefold()
    message_id = message_id.strip().casefold()
    order_ref = order_ref.strip().casefold()
    subject = subject.strip().casefold()
    body = body.strip().casefold()
    category = category or None
    classification_source = classification_source or None
    counting = counting or None
    channel = channel.strip() if channel else None
    channel = channel or None
    received_from = received_from or None
    received_to = received_to or None

    matched_rows = [
        message
        for message in messages
        if _matches(
            message,
            needle,
            message_id,
            order_ref,
            subject,
            body,
            category,
            classification_source,
            counting,
            channel,
            received_from,
            received_to,
        )
    ]
    matched = len(matched_rows)
    pages = math.ceil(matched / page_size) if matched else 0
    if pages and page > pages:
        page = pages
    start = (page - 1) * page_size if matched else 0
    channels = sorted({_text(message.get("channel")) for message in messages if message.get("channel")})
    return {
        "page": page if matched else 1,
        "page_size": page_size,
        "pages": pages,
        "matched": matched,
        "total": len(messages),
        "channels": channels,
        "messages": matched_rows[start : start + page_size],
    }
