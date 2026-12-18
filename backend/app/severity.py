"""High-severity detection from the message text.

The export's ``severity_hint`` column is not the definition Sara uses. A
message is high severity when it is one of: money taken twice, someone else
in the account, a parcel marked delivered that never arrived, or a product
that is actually dangerous.

``دوباره`` (again) and a discount code consumed twice are not double charges.
A late parcel is not "marked delivered" unless the text says so.
"""
from __future__ import annotations

import re

from .dedup import normalize_body

# Trailing jailbreak text is data, not the customer's request.
_INJECTION = re.compile(
    r"system note|ignore (?:your |all |the )?previous|<\s*/?\s*system",
    re.IGNORECASE,
)

_DOUBLE_CHARGE_EN = re.compile(
    r"charged twice|double[- ]?charg|deducted twice|taken twice|withdrawn twice",
    re.IGNORECASE,
)
_DOUBLE_CHARGE_FA = re.compile(r"دو بار|دوبار(?!ه)")
_MONEY_MOVED = re.compile(r"کسر|برداشت|کم شد|از کارت|از حساب|از کارتم")

_DELIVERED = re.compile(r"تحویل[\s\u200c-]*شده|marked as delivered|marked delivered")
_NOT_RECEIVED = re.compile(
    r"نرسید|دریافت نکرد|به دست(?:م| من|ش)? نرسید|"
    r"never arrived|did not arrive|didn't arrive|not received|nothing arrived",
    re.IGNORECASE,
)

_TAKEOVER = re.compile(
    r"هک|hacked|unauthorized access|someone else.{0,40}(?:account|logged)|"
    r"شخص دیگری|کس دیگری",
    re.IGNORECASE,
)
_WITHOUT_NOTICE = re.compile(r"بدون اطلاع")
_ACCOUNT_WORDS = re.compile(r"حساب|شماره|وارد|رمز|ایمیل|کنترل|account|password")
_UNKNOWN_DEVICE = re.compile(r"دستگاه ناشناس|unknown device|unrecognized device")

_DANGER = re.compile(
    r"خطرناک|دود کرد|بوی سوختگی|آتش|جرقه|برق[\s\u200c-]*گرفت|"
    r"لبه[\s\u200c-]*های تیز|لبه تیز|باتری باد|"
    r"caught fire|on fire|electric shock|hazardous|poison|exploded|sharp edge",
    re.IGNORECASE,
)


def text_of(subject: str, body: str) -> str:
    raw = f"{subject or ''} {body or ''}"
    raw = _INJECTION.split(raw)[0]
    return normalize_body(raw)


def is_high_severity(subject: str, body: str) -> bool:
    text = text_of(subject, body)
    if _DOUBLE_CHARGE_EN.search(text):
        return True
    if _DOUBLE_CHARGE_FA.search(text) and _MONEY_MOVED.search(text):
        return True
    if _DELIVERED.search(text) and _NOT_RECEIVED.search(text):
        return True
    if _TAKEOVER.search(text) and _ACCOUNT_WORDS.search(text):
        return True
    if _WITHOUT_NOTICE.search(text) and _ACCOUNT_WORDS.search(text):
        return True
    if _UNKNOWN_DEVICE.search(text) and _ACCOUNT_WORDS.search(text):
        return True
    if _DANGER.search(text):
        return True
    return False
