"""End-to-end analysis pipeline shared by the API and the CLI."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import IO, Any

import pandas as pd

from .classify import classify_messages
from .config import CATEGORIES, Settings, get_settings
from .dedup import mark_duplicates
from .ingest import load_messages
from .orders import extract_order_ref
from .sla import SLA_MINUTES, add_business_minutes, calendar_payload
from .urgency import is_urgent


def parse_now(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    ts = pd.Timestamp(value)
    if pd.isna(ts):
        raise ValueError("now must be a valid timestamp")
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    return ts.tz_convert("UTC").to_pydatetime()


def _iso(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    return pd.Timestamp(value).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _group_answered_at(df: pd.DataFrame) -> pd.Series:
    """Earliest reply in a duplicate group. One reply closes the whole group."""
    parent = [
        dup if isinstance(dup, str) and dup else mid
        for mid, dup in zip(df["message_id"], df["duplicate_of"])
    ]
    grouped = df.assign(_parent=parent).groupby("_parent", sort=False)["answered_at"]
    earliest: dict[str, Any] = {}
    for key, values in grouped:
        present = [value for value in values if not pd.isna(value)]
        earliest[str(key)] = min(present) if present else pd.NaT
    return pd.Series([earliest[str(key)] for key in parent], index=df.index)


def enrich(df: pd.DataFrame, now: datetime, settings: Settings) -> pd.DataFrame:
    """Add order_ref, duplicate_of, category, high_severity and is_urgent."""
    df = df.copy()
    df["order_ref"] = [extract_order_ref(o, b) for o, b in zip(df["order_ref"], df["body"])]
    df["duplicate_of"] = mark_duplicates(df)
    df["answered_at"] = _group_answered_at(df)

    canonical = df["duplicate_of"].isna()
    provenance: dict[str, str] = {}
    categories, highs = classify_messages(df.loc[canonical], settings, provenance)
    df["classification_source"] = [
        provenance.get(dup if isinstance(dup, str) and dup else mid, "rules")
        for mid, dup in zip(df["message_id"], df["duplicate_of"])
    ]
    by_cat = dict(zip(df.loc[canonical, "message_id"], categories))
    by_high = dict(zip(df.loc[canonical, "message_id"], highs))
    df["category"] = [
        by_cat.get(dup if isinstance(dup, str) and dup else mid, "other")
        for mid, dup in zip(df["message_id"], df["duplicate_of"])
    ]
    df["high_severity"] = [
        bool(by_high.get(dup if isinstance(dup, str) and dup else mid, False))
        for mid, dup in zip(df["message_id"], df["duplicate_of"])
    ]

    sla_minutes = int(round(settings.urgent_sla_business_hours * 60))
    df["is_urgent"] = [
        bool(is_canonical)
        and is_urgent(high, received, answered, now, sla_minutes)
        for is_canonical, high, received, answered in zip(
            canonical, df["high_severity"], df["received_at"], df["answered_at"]
        )
    ]
    return df


def _attention(df: pd.DataFrame, now: datetime, sla_minutes: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in df.itertuples(index=False):
        if row.duplicate_of is not None or not row.high_severity:
            continue
        if pd.isna(row.received_at):
            continue
        if not pd.isna(row.answered_at) and row.answered_at <= now:
            continue
        received = row.received_at.to_pydatetime()
        deadline = add_business_minutes(received, sla_minutes)
        rows.append(
            {
                "message_id": row.message_id,
                "received_at": _iso(row.received_at),
                "sla_deadline": deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "high_severity": True,
            }
        )
    return rows


def build_report(df: pd.DataFrame, now: datetime, settings: Settings, include_details: bool = False) -> dict[str, Any]:
    unique = df[df["duplicate_of"].isna()]
    counts = unique["category"].value_counts()
    sla_minutes = int(round(settings.urgent_sla_business_hours * 60)) or SLA_MINUTES

    messages: list[dict[str, Any]] = []
    for row in df.itertuples(index=False):
        item: dict[str, Any] = {
            "message_id": row.message_id,
            "category": row.category,
            "is_urgent": bool(row.is_urgent),
            "order_ref": row.order_ref if row.order_ref else None,
            "duplicate_of": row.duplicate_of if row.duplicate_of else None,
        }
        if include_details:
            item.update(
                {
                    "customer_id": row.customer_id,
                    "channel": row.channel,
                    "received_at": _iso(row.received_at),
                    "answered_at": _iso(row.answered_at),
                    "subject": row.subject,
                    "body": row.body,
                    "severity_hint": row.severity_hint or None,
                    "high_severity": bool(row.high_severity),
                    "classification_source": row.classification_source,
                }
            )
        messages.append(item)

    report: dict[str, Any] = {
        "total_unique_messages": int(len(unique)),
        "category_counts": {name: int(counts.get(name, 0)) for name in CATEGORIES},
        "urgent_message_ids": sorted(unique.loc[unique["is_urgent"], "message_id"].tolist()),
        "messages": messages,
    }
    if include_details:
        report["classification"] = {
            "llm_configured": bool(settings.llm_base_url),
            "llm_messages": int((unique["classification_source"] == "llm").sum()),
            "rule_messages": int((unique["classification_source"] == "rules").sum()),
        }
        report["attention"] = _attention(df, now, sla_minutes)
        report["calendar"] = calendar_payload()
        report["calendar"]["slaMinutes"] = sla_minutes
        report["warnings"] = [
            f"{row.message_id}: invalid {field}"
            for row in df.itertuples(index=False)
            for field in ("received_at", "answered_at")
            if getattr(row, f"invalid_{field}", False)
        ]
    return report


def analyze(
    source: str | Path | IO[bytes] | IO[str],
    now: datetime | None = None,
    settings: Settings | None = None,
    include_details: bool = False,
) -> dict[str, Any]:
    settings = settings or get_settings()
    now = now or datetime.now(timezone.utc)
    df = load_messages(source)
    df = enrich(df, now, settings)
    return build_report(df, now, settings, include_details=include_details)
