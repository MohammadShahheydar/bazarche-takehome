"""Write predictions.csv for an unlabeled export.

    python -m app.predict --input /data/eval_messages.csv --output predictions.csv --now 2026-04-15T07:00:00Z
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from .analysis import analyze, parse_now


def write_predictions(report: dict, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["message_id", "category", "is_urgent"])
        for message in report["messages"]:
            writer.writerow(
                [
                    message["message_id"],
                    message["category"],
                    "true" if message["is_urgent"] else "false",
                ]
            )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.predict")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--now", required=True, help="reference time, ISO-8601 UTC")
    args = parser.parse_args(argv)
    report = analyze(args.input, now=parse_now(args.now))
    write_predictions(report, args.output)
    urgent = sum(1 for message in report["messages"] if message["is_urgent"])
    print(f"wrote {args.output}: {len(report['messages'])} rows, {urgent} urgent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
