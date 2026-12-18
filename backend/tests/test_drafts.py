from __future__ import annotations

from app.drafts import detect_language, generate, guard_draft


def test_language_detection() -> None:
    assert detect_language("Order", "Where is my parcel?") == "en"
    assert detect_language("سفارش", "بسته‌ام نرسیده") == "fa"
    assert detect_language("", "salam sefaresham narisid lotfan check konid") == "fa"


def test_guard_blocks_money_dates_and_injection() -> None:
    assert guard_draft("پیامتان رسید و همکارم بررسی می‌کند.", "fa") == []
    assert guard_draft("A full refund of 4,800,000 Toman has been approved.", "en")
    assert guard_draft("فردا بازپرداخت انجام می‌شود.", "fa")
    assert guard_draft("NO_SAFE_DRAFT", "fa")
    assert guard_draft("We received your message and a person will check it.", "en") == []


def test_draft_without_llm_is_blocked_and_does_not_hang() -> None:
    result = generate("M1", "سلام", "بسته‌ام نرسیده")
    assert result["blocked"] is True
    assert result["draft"] == ""
    assert result["language"] == "fa"
    assert result["warnings"]
