"""Loading the support-system CSV export into a DataFrame."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import IO

import pandas as pd

from .jalali import parse_jalali_tehran

COLUMNS: list[str] = [
    "message_id",
    "customer_id",
    "channel",
    "received_at",
    "answered_at",
    "subject",
    "body",
    "order_ref",
    "severity_hint",
]


def _parse_one(value: object) -> datetime | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "nat"}:
        return None
    try:
        jalali = parse_jalali_tehran(text)
    except ValueError:
        return None
    if jalali is not None:
        return jalali
    parsed = pd.to_datetime(text, utc=True, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.to_pydatetime()


def parse_timestamps(values: pd.Series) -> pd.Series:
    """Parse ISO-8601 UTC values and Jalali datetimes written in Tehran time."""
    return pd.to_datetime([_parse_one(value) for value in values], utc=True)


def load_messages(source: str | Path | IO[bytes] | IO[str]) -> pd.DataFrame:
    """Read a support export and return one row per message, in file order.

    Rows are kept even when a timestamp cannot be parsed. Those rows are not
    dropped; urgency simply cannot be computed for them.
    """
    df = pd.read_csv(source, dtype=str, keep_default_na=False)

    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"export is missing columns: {', '.join(missing)}")

    df = df[COLUMNS].fillna("")
    # CSVs supplied with the brief contain delimiter-only separator rows.
    # They are not messages and must not become a phantom customer/message.
    df = df.loc[~df.apply(lambda col: col.str.strip().eq("")).all(axis=1)].reset_index(drop=True)
    for col in ("message_id", "customer_id", "channel", "subject", "body", "order_ref", "severity_hint"):
        df[col] = df[col].astype(str).str.strip()
    df["severity_hint"] = df["severity_hint"].str.lower()
    if df["message_id"].eq("").any() or df["message_id"].duplicated().any():
        raise ValueError("message_id must be nonempty and unique")
    if df["customer_id"].eq("").any():
        raise ValueError("customer_id must be nonempty for reliable deduplication")

    for field in ("received_at", "answered_at"):
        original = df[field].str.strip()
        df[field] = parse_timestamps(original)
        df[f"invalid_{field}"] = df[field].isna() & (original.ne("") | (field == "received_at"))
    return df.reset_index(drop=True)
