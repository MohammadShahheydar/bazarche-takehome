"""Duplicate detection: the same customer resending the same text."""
from __future__ import annotations

import re
import unicodedata

import pandas as pd

from .jalali import fold_digits

_WHITESPACE = re.compile(r"\s+")
_LETTER_FOLDS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه"})


def normalize_body(text: str) -> str:
    """Canonical form of a message body used for duplicate comparison.

    NFC/NFKC, Arabic yeh/kaf folded to Persian, digits folded to Latin,
    whitespace collapsed, then case-folded.
    """
    text = unicodedata.normalize("NFKC", text or "")
    text = text.translate(_LETTER_FOLDS)
    text = fold_digits(text)
    text = _WHITESPACE.sub(" ", text)
    return text.strip().casefold()


def dedup_key(customer_id: str, body: str) -> str:
    return f"{(customer_id or '').strip()}|{normalize_body(body)}"


def mark_duplicates(df: pd.DataFrame) -> pd.Series:
    """Return a Series aligned to ``df``.

    The value is the canonical ``message_id`` for a resend, or ``None`` for
    the earliest message in the group. Ties keep file order. Messages with an
    unparseable ``received_at`` sort after dated ones and still keep file order
    among themselves.
    """
    keys = [dedup_key(c, b) for c, b in zip(df["customer_id"], df["body"])]
    missing_time = df["received_at"].isna()
    order = df.assign(_key=keys, _pos=range(len(df)), _missing=missing_time).sort_values(
        ["_missing", "received_at", "_pos"], kind="stable"
    )

    canonical_for_key: dict[str, str] = {}
    duplicate_of: dict[int, str | None] = {}
    for idx, key, message_id in zip(order.index, order["_key"], order["message_id"]):
        if key in canonical_for_key:
            duplicate_of[idx] = canonical_for_key[key]
        else:
            canonical_for_key[key] = message_id
            duplicate_of[idx] = None

    return pd.Series([duplicate_of[i] for i in df.index], index=df.index, dtype=object)
