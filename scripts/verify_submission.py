"""Offline, reproducible CLI/predictions contract check; no API quota used."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
environment = {**os.environ, 'LLM_BASE_URL': '', 'URGENT_SLA_BUSINESS_HOURS': '2'}
with tempfile.TemporaryDirectory() as directory:
    output = Path(directory) / 'out.json'
    subprocess.run([sys.executable, '-m', 'app.cli', 'analyze', '--input', str(ROOT / 'data/eval_messages.csv'),
                    '--output', str(output), '--now', '2026-04-15T07:00:00Z'],
                   cwd=ROOT / 'backend', env=environment, check=True)
    report = json.loads(output.read_text(encoding='utf-8'))
    assert set(report) == {'total_unique_messages', 'category_counts', 'urgent_message_ids', 'messages'}
    assert sum(report['category_counts'].values()) == report['total_unique_messages']
    assert all(set(m) == {'message_id', 'category', 'is_urgent', 'order_ref', 'duplicate_of'} for m in report['messages'])
    assert all(not m['is_urgent'] for m in report['messages'] if m['duplicate_of'])
    with (ROOT / 'predictions.csv').open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ['message_id', 'category', 'is_urgent']
        predictions = list(reader)
    expected = [{'message_id': m['message_id'], 'category': m['category'], 'is_urgent': str(m['is_urgent']).lower()} for m in report['messages']]
    assert predictions == expected, 'Predictions differ from the CLI at EXPORT_INFO time'
    with (ROOT / 'data/eval_messages.csv').open(encoding='utf-8-sig', newline='') as stream:
        source_ids = [r['message_id'] for r in csv.DictReader(stream) if any((v or '').strip() for v in r.values())]
    assert [r['message_id'] for r in predictions] == source_ids
    print(f'PASS: exact CLI schema, count invariants, {len(predictions)} prediction rows, export-time parity')
