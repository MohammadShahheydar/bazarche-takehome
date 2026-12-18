from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.ingest import load_messages


def test_loads_all_clean_rows(sample_csv: Path) -> None:
    df = load_messages(sample_csv)
    assert list(df["message_id"]) == ["M001", "M002", "M003", "M004"]
    assert "does not work" in df.loc[3, "body"]


def test_jalali_timestamp_and_bad_row_are_kept(tmp_path: Path) -> None:
    path = tmp_path / "jalali.csv"
    path.write_text(
        "message_id,customer_id,channel,received_at,answered_at,subject,body,order_ref,severity_hint\n"
        "M1,C1,app,۱۴۰۵/۰۸/۰۴ ۱۱:۳۰,۱۴۰۵/۰۸/۰۴ ۱۲:۰۰,موضوع,متن,,low\n"
        "M2,C2,app,not-a-date,,موضوع,متن,,low\n",
        encoding="utf-8",
    )
    df = load_messages(path)
    assert list(df["message_id"]) == ["M1", "M2"]
    assert df.loc[0, "received_at"] == pd.Timestamp("2026-10-26T08:00:00Z")
    assert df.loc[0, "answered_at"] == pd.Timestamp("2026-10-26T08:30:00Z")
    assert pd.isna(df.loc[1, "received_at"])


def test_iso_timestamps_are_utc(sample_csv: Path) -> None:
    df = load_messages(sample_csv)
    assert df.loc[0, "received_at"] == pd.Timestamp("2026-10-26T08:00:00Z")
    assert str(df["received_at"].dt.tz) == "UTC"
    assert pd.isna(df.loc[1, "answered_at"])
