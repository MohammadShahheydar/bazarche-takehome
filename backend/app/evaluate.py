"""Compare analyzer output with a hand-labeled sample.

    python -m app.evaluate --labels data/labels_sample.csv --input data/messages_sample.csv --now 2026-08-24T07:00:00Z

``labels_sample.csv`` columns: message_id,category,high_severity
high_severity is true or false. Urgency is not labeled: it is fully determined
by high severity, the reply timestamp, and the business calendar.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

from .analysis import analyze, parse_now
from .config import CATEGORIES


def _load_labels(path: Path) -> dict[str, tuple[str, bool]]:
    labels: dict[str, tuple[str, bool]] = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            labels[row["message_id"]] = (row["category"], row["high_severity"].strip().lower() == "true")
    return labels


def _prf(truth: list[bool], pred: list[bool]) -> tuple[float, float]:
    tp = sum(t and p for t, p in zip(truth, pred))
    fp = sum((not t) and p for t, p in zip(truth, pred))
    fn = sum(t and (not p) for t, p in zip(truth, pred))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return precision, recall


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.evaluate")
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--now", required=True)
    args = parser.parse_args(argv)

    labels = _load_labels(args.labels)
    report = analyze(args.input, now=parse_now(args.now), include_details=True)
    by_id = {message["message_id"]: message for message in report["messages"]}

    confusion: Counter[tuple[str, str]] = Counter()
    correct = 0
    high_truth: list[bool] = []
    high_pred: list[bool] = []
    missing = 0
    for message_id, (category, high) in labels.items():
        message = by_id.get(message_id)
        if message is None:
            missing += 1
            continue
        confusion[(category, message["category"])] += 1
        correct += category == message["category"]
        high_truth.append(high)
        high_pred.append(bool(message["high_severity"]))

    labeled = len(labels) - missing
    accuracy = correct / labeled if labeled else 0.0
    precision, recall = _prf(high_truth, high_pred)
    print(f"labeled={labeled} missing={missing}")
    print(f"category_accuracy={accuracy:.3f}")
    print(f"high_severity_precision={precision:.3f} recall={recall:.3f}")
    print("confusion truth -> predicted")
    for truth in CATEGORIES:
        row = " ".join(f"{confusion[(truth, pred)]:3d}" for pred in CATEGORIES)
        print(f"{truth:16} {row}")
    print("columns: " + " ".join(CATEGORIES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
