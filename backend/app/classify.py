"""Category classification: LLM when configured, keyword rules otherwise."""
from __future__ import annotations

import re

import pandas as pd

from .config import Settings
from .llm import LLMClient, LLMUnavailable, MessageToClassify
from .severity import is_high_severity, text_of

KEYWORDS: dict[str, tuple[str, ...]] = {
    "refund": (
        "refund", "money back", "bargasht", "pas bedid",
        "مرجوع", "بازگشت وجه", "برگشت پول", "پول برنگشته", "استرداد", "عودت",
        "برگرد", "پس بد", "پس بگیر", "پشیم", "pas bed",
    ),
    "payment": (
        "payment", "paid", "charged", "card", "wallet", "invoice", "factor", "pardakht",
        "sharj", "kif pool", "kif pul",
        "پرداخت", "برداشت", "کارت", "کیف پول", "فاکتور", "تراکنش", "درگاه", "کسر",
        "تخفیف",
    ),
    "delivery": (
        "delivery", "deliver", "arrive", "arrived", "shipping", "courier", "tracking",
        "package", "parcel", "tahvil", "ersal", "post", "narisid",
        "ارسال", "تحویل", "مرسوله", "پیک", "بسته", "پست", "رهگیری", "نرسید",
        "آدرس",
    ),
    "product_quality": (
        "is broken", "was broken", "arrived broken", "came broken", "broken item",
        "damaged", "defective", "quality", "fake", "not working", "wrong item",
        "different item", "manual", "install", "colour", "color", "kharab", "rang", "taviz",
        "خراب", "شکسته", "کیفیت", "معیوب", "تقلبی", "رنگ", "لک", "راهنما",
        "انقضا", "stopped working",
        "نصب", "مشخصات", "تعویض", "دود", "سوخت", "خطرناک", "جرقه",
    ),
    "account": (
        "account", "password", "login", "log in", "sign in", "otp", "hesab", "ramz",
        "حساب", "رمز", "ورود", "پسورد", "کد تایید", "کد تأیید", "شماره موبایل", "هک",
        "تأیید ایمیل", "تایید ایمیل",
    ),
}

# Refund before payment before account, so "give me my money back" and
# "I can't log in, so fix that first" beat a mentioned order.
CATEGORY_ORDER: tuple[str, ...] = ("refund", "payment", "account", "product_quality", "delivery")


def _has_keyword(text: str, word: str) -> bool:
    """Persian phrases match as substrings. Latin ones must be whole words,
    so ``rang`` does not fire inside ``strange``."""
    if any("\u0600" <= char <= "\u06FF" for char in word):
        return word in text
    # Start boundary only: "refund" matches "refunded", "rang" does not match "strange".
    return re.search(rf"(?<![a-z0-9]){re.escape(word)}", text) is not None


def classify_keywords(subject: str, body: str) -> str:
    text = text_of(subject, body)
    looks_like_photo = any(_has_keyword(text, word) for word in ("عکس", "تصویر", "aks", "photo", "photos"))
    looks_different = any(
        _has_keyword(text, word)
        for word in ("فرق", "متفاوت", "fargh", "different", "rang", "رنگ", "colour", "color")
    )
    if looks_like_photo and looks_different:
        return "product_quality"
    # "Restore access first" is an account problem even when a wallet is mentioned.
    login_blocked = any(
        _has_keyword(text, word)
        for word in ("can't log in", "cannot log in", "cant log in", "restore access", "unable to log")
    )
    if login_blocked:
        return "account"
    for category in CATEGORY_ORDER:
        if any(_has_keyword(text, word) for word in KEYWORDS[category]):
            return category
    return "other"


def _keyword_frame(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    categories = [classify_keywords(s, b) for s, b in zip(df["subject"], df["body"])]
    severities = [is_high_severity(s, b) for s, b in zip(df["subject"], df["body"])]
    return (
        pd.Series(categories, index=df.index, dtype=object),
        pd.Series(severities, index=df.index, dtype=bool),
    )


def classify_messages(df: pd.DataFrame, settings: Settings, provenance: dict[str, str] | None = None) -> tuple[pd.Series, pd.Series]:
    """Return ``(category, high_severity)`` aligned to ``df``.

    Severity from the rules is kept even when the model is used, so a clear
    double-charge or unsafe product is not dropped if the model says "low".
    The model's own ``high`` is also kept. Category comes from the model when
    the answer is usable, otherwise from the keyword rules.
    """
    keyword_category, keyword_high = _keyword_frame(df)
    if provenance is not None:
        provenance.update({str(mid): "rules" for mid in df["message_id"]})
    if df.empty or not settings.llm_base_url:
        return keyword_category, keyword_high

    client = LLMClient(settings)
    batch = [
        MessageToClassify(message_id=str(m), subject=str(s), body=str(b))
        for m, s, b in zip(df["message_id"], df["subject"], df["body"])
    ]
    try:
        results = client.classify(batch)
    except (LLMUnavailable, KeyError, TypeError, ValueError):
        results = {}

    categories: list[str] = []
    highs: list[bool] = []
    for message_id, key_cat, key_high in zip(df["message_id"], keyword_category, keyword_high):
        found = results.get(str(message_id))
        if found is None:
            categories.append(key_cat)
            highs.append(bool(key_high))
            continue
        categories.append(found.category)
        if provenance is not None:
            provenance[str(message_id)] = "llm"
        highs.append(bool(key_high) or found.severity == "high")
    return (
        pd.Series(categories, index=df.index, dtype=object),
        pd.Series(highs, index=df.index, dtype=bool),
    )
