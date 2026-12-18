from __future__ import annotations

import pytest

from app.message_page import page_messages
from app.store import AnalysisStore


def _row(message_id: str, **extra: object) -> dict:
    message = {
        "message_id": message_id,
        "customer_id": "C1",
        "category": "other",
        "classification_source": "rules",
        "duplicate_of": None,
        "order_ref": None,
        "channel": "app",
        "subject": "",
        "body": "",
    }
    message.update(extra)
    return message


def test_filters_apply_before_pagination_and_keep_order() -> None:
    messages = [
        _row("M1", category="payment", body="Charged twice", order_ref="BZ-1", channel="email"),
        _row("M2", category="account", subject="Password", classification_source="llm"),
        _row("M3", category="payment", body="Another charge", duplicate_of="M1", channel="email"),
        _row("M4", category="delivery", body="Where is my order"),
    ]
    page = page_messages(messages, category="payment", page_size=1, page=2)
    assert page["matched"] == 2
    assert page["total"] == 4
    assert page["pages"] == 2
    assert [row["message_id"] for row in page["messages"]] == ["M3"]
    assert page_messages(messages, classification_source="llm")["messages"][0]["message_id"] == "M2"
    assert page_messages(messages, counting="duplicate")["matched"] == 1
    assert page_messages(messages, counting="unique", channel="email")["matched"] == 1
    assert page_messages(messages, q="password")["messages"][0]["message_id"] == "M2"
    assert page_messages(messages, q="حساب")["messages"][0]["message_id"] == "M2"
    assert page_messages(messages, q="bz-1")["matched"] == 1


def test_empty_match_and_page_past_the_end() -> None:
    page = page_messages([_row("M1")], q="missing", page=4)
    assert page["matched"] == 0
    assert page["pages"] == 0
    assert page["page"] == 1
    assert page["messages"] == []
    clamped = page_messages([_row("M1"), _row("M2")], page=9, page_size=1)
    assert clamped["page"] == 2
    assert clamped["messages"][0]["message_id"] == "M2"


def test_each_column_filter_and_tehran_day() -> None:
    messages = [
        _row("M1", subject="سلام", body="متن سفارش", order_ref="BZ-9", received_at="2026-10-26T20:30:00Z"),
        _row("M2", subject="other", body="elsewhere", received_at="2026-10-26T08:00:00Z"),
    ]
    assert [row["message_id"] for row in page_messages(messages, message_id="m1")["messages"]] == ["M1"]
    assert page_messages(messages, subject="سلام", body="متن", order_ref="bz-9")["matched"] == 1
    late = page_messages(messages, received_from="2026-10-27", received_to="2026-10-27")
    assert [row["message_id"] for row in late["messages"]] == ["M1"]
    early = page_messages(messages, received_to="2026-10-26")
    assert [row["message_id"] for row in early["messages"]] == ["M2"]


def test_rejects_bad_page_size() -> None:
    with pytest.raises(ValueError):
        page_messages([], page_size=0)


def test_store_keeps_newest_analyses() -> None:
    store = AnalysisStore(limit=2)
    first = store.put([_row("A")])
    second = store.put([_row("B")])
    store.get(first)
    third = store.put([_row("C")])
    assert store.get(second) is None
    assert store.get(first)[0]["message_id"] == "A"
    assert store.get(third)[0]["message_id"] == "C"
    submitted = [_row("D", body="original")]
    stored_id = store.put(submitted)
    submitted[0]["body"] = "mutated"
    assert store.get(stored_id)[0]["body"] == "original"
